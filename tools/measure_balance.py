"""Reproducible combat labs and AI-bot runs; neither represents human skill."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.model import World,Enemy,BALANCE
from game.skills import CATALOG,budget,offer,upgrade,validate_skills
from game.equipment import bonuses as equipment_bonuses
from game.difficulty import difficulty_at,monster_stats,SETTINGS
from game.rewards import initial_character,settle_run

DT=1/60
LEVELS=(1,10,22,50)


def build(character_id,level,style='mixed'):
    character=initial_character()
    character.update(level=level,skill_points=budget(level))
    common_limit=0 if style=='dedicated' else {1:0,10:8,22:16,50:58}[level]
    common_spent=0
    nodes=CATALOG[character_id]
    for _ in range(8):
        for node in nodes:
            if node['group']!='common':continue
            cost,_=offer(character_id,character,node['id'])
            if cost is not None and common_spent+cost<=common_limit:
                upgrade(character_id,character,node['id'])
                common_spent+=cost
    dedicated=[n for n in nodes if n['group']!='common']
    # Open both attack branches before round-robin investment in their effects.
    dedicated.sort(key=lambda n:n['id']!='unlock')
    for _ in range(10):
        for node in dedicated:
            if offer(character_id,character,node['id'])[0] is not None:
                upgrade(character_id,character,node['id'])
    assert validate_skills(character_id,character['skills'])+character['skill_points']==budget(level)
    return character


def gear(name):
    if name=='none':return {}
    kinds={'common':('bell','feather_pen','leaf_cape'),
           'legendary':('bell','feather_pen','magic_book')}[name]
    rarity='common' if name=='common' else 'legendary'
    items=[dict(id=str(i),definition=f'{kind}_{rarity}',enhancement=0,stacks=0,locked=False)
           for i,kind in enumerate(kinds)]
    return equipment_bonuses(dict(items=items,unlocked_slots=3,equipment_slots=['0','1','2']))


def inputs(world):
    """Same reactive rules for each cat, with its actual preferred attack range."""
    c=world.cat
    targets=[e for e in world.enemies if e.targetable]
    target=min(targets,key=lambda e:math.hypot(e.x-c.x,e.y-c.y-26),default=None)
    keys=set()
    danger=any(e.exposed and math.hypot(e.x-c.x,e.y-c.y-24)<65 for e in world.enemies)
    if target is not None:
        dx,dy=target.x-c.x,target.y-c.y-26
        world.aim=(target.x,target.y)
        preferred={'nabi':220,'ninja':160,'black':world.stats['radius']*.65,
                   'witch':world.stats['radius']*.9,'baby':world.stats['radius']*.7}[world.character_id]
        if abs(dx)>preferred+15:keys.add('right' if dx>0 else 'left')
        elif abs(dx)<max(25,preferred-35):keys.add('left' if dx>0 else 'right')
        if dy < -65 and c.grounded and c.y>BALANCE['ground']:
            world.jump({'down'})
        elif (dy>65 or danger) and (c.grounded or c.vy<0 and c.jumps_used<world.stats['jumps']):
            world.jump(keys)
        if danger and c.dash_charges and c.dash_left<=0:
            world.dash(keys or {'left' if dx>0 else 'right'})
        # Do not deliberately cancel the ninja's unfinished three-shot burst.
        if world.stats['unlock'] and c.pierce_charges and not world.volley_left:
            world.shoot(True)
        if c.ammo and not world.volley_left:world.shoot()
    else:
        food=[i for i in world.items if i.state not in ('PRE_SPAWN_WARNING','COLLECTED','DESPAWN')]
        item=min(food,key=lambda i:math.hypot(i.x-c.x,i.y-c.y-18),default=None)
        if item is not None:
            dx=item.x-c.x
            if abs(dx)>12:keys.add('right' if dx>0 else 'left')
            if item.y>c.y+55 and (c.grounded or c.vy<0):world.jump(keys)
    return keys


def quantiles(values):
    if not values:return {}
    ordered=sorted(values)
    return dict(mean=round(statistics.mean(values),4),
                p95=round(ordered[math.ceil(len(ordered)*.95)-1],4),
                p99=round(ordered[math.ceil(len(ordered)*.99)-1],4),maximum=round(max(values),4))


def damage_lab(character_id,level,distance=100,count=1,pickups=0,seconds=30,equipment='none'):
    character=build(character_id,level)
    w=World(17,character_id=character_id,skills=character['skills'],bonuses=gear(equipment))
    w.next_spawn_at=w.next_bandage_at=math.inf
    w.items=[]
    w.spawn_food=lambda count:None
    w.update_enemy=lambda enemy,dt:None
    w.cat.invincible=seconds+1
    w.cat.x=400
    for _ in range(pickups):w.collect_churu()
    for index in range(count):
        enemy=Enemy(w.cat.x+distance+(index%3)*16,w.cat.y+26+(index//3)*16,
                    species='bee',spawn_grace=0)
        # These are explicitly indestructible lab dummies, not altered game enemies.
        enemy.hp=enemy.max_hp=1_000_000
        w.enemies.append(enemy)
    w.aim=(w.enemies[0].x,w.enemies[0].y)
    events=Counter()
    for _ in range(round(seconds/DT)):
        if w.cat.ammo and not w.volley_left:w.shoot()
        w.update(DT)
        events.update(w.events)
        w.events.clear()
    damage=sum(e.max_hp-e.hp for e in w.enemies)
    return dict(character=character_id,level=level,spent=budget(level)-character['skill_points'],
                equipment=equipment,distance=distance,targets=count,pickups=pickups,seconds=seconds,
                damage=round(damage,6),total_dps=round(damage/seconds,6),hits=events['enemy_hit'],
                orbs=len(w.orb_positions),skills=character['skills'])


def combat_run(character_id,level,start=0,seconds=120,seed=17,equipment='none',protected=False,style='mixed'):
    character=build(character_id,level,style)
    w=World(seed,character_id=character_id,skills=character['skills'],bonuses=gear(equipment))
    w.time=start
    w.next_spawn_at=start+.25
    w.next_bandage_at=start+SETTINGS['bandage_interval']
    if protected:w.cat.invincible=seconds+1
    events=Counter()
    frame_costs=[]
    peak=peak_projectiles=cap_frames=0
    for _ in range(round(seconds/DT)):
        before=time.perf_counter()
        keys=inputs(w)
        w.update(DT,keys)
        frame_costs.append((time.perf_counter()-before)*1000)
        events.update(w.events)
        w.events.clear()
        alive=sum(e.alive for e in w.enemies)
        peak=max(peak,alive)
        peak_projectiles=max(peak_projectiles,len(w.projectiles))
        cap_frames+=int(alive>=w.rules['cap'])
        if w.mode!='PLAYING':break
    elapsed=w.time-start
    died=w.mode in ('DYING','GAME_OVER')
    # A projected death settlement uses the real reward code, never Store/user saves.
    w.mode='GAME_OVER'
    w.end_reason='death'
    settlement=settle_run(dict(characters={character_id:character}),w)
    return dict(character=character_id,level=level,equipment=equipment,seed=seed,start=start,build_style=style,
                requested_seconds=seconds,elapsed=round(elapsed,3),protected=protected,died=died,
                kills=sum(w.run_kills.values()),kills_by_species=w.run_kills,
                hits_taken=events['hurt'],hits_dealt=events['enemy_hit'],pickups=w.pickups,
                raw_exp=w.run_exp,raw_gold=w.run_gold,settled_gold=settlement['gold_gained'],
                projected_level=settlement['level_after'],exp_bonus=settlement['exp_percent'],
                gold_bonus=settlement['gold_percent'],peak_alive=peak,peak_projectiles=peak_projectiles,
                cap_fraction=round(cap_frames/len(frame_costs),4),spawn_stats=w.spawn_stats,
                model_frame_ms=quantiles(frame_costs))


def snapshot():
    paths=['config/combat.json','config/endless.json','config/skills.json','config/equipment.json',
           'config/rewards.json','game/combat.py','game/skills.py','game/model.py','game/app.py',
           'tools/measure_balance.py']
    return {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tag',default='baseline')
    parser.add_argument('--quick',action='store_true')
    parser.add_argument('--pressure-levels',type=int,nargs='*',default=[1,50])
    parser.add_argument('--campaign-only',action='store_true')
    parser.add_argument('--characters',nargs='+',choices=list(CATALOG),default=list(CATALOG))
    parser.add_argument('--output-dir',type=Path,default=ROOT/'output/balance_v1')
    args=parser.parse_args()
    out=args.output_dir
    out.mkdir(parents=True,exist_ok=True)
    result=dict(conditions=dict(bot='reactive deterministic heuristic, not human play',
        labs='basic attacks only, stationary high-HP dummies, real cooldowns, AI disabled',
        protected='invincible pressure/economy experiment, not survival evidence',
        builds='same total point budget; common budget 0/8/16/58 at levels 1/10/22/50',
        equipment='valid three-slot common or legendary +0, no stacks',
        settlement='hypothetical death at run end; no production saves'),hashes=snapshot(),
        builds={cid:{level:build(cid,level) for level in LEVELS} for cid in CATALOG},
        labs=[],runs=[],pressure=[],monster_curve={})
    def save():
        path=out/f'{args.tag}.json'
        temporary=path.with_suffix('.tmp')
        temporary.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        temporary.replace(path)
    if args.campaign_only:
        result['continuous']=[]
        result['dedicated']=[]
        result['geared']=[]
        for cid in args.characters:
            for level in (1,50):
                for seed in (17,41,73):
                    result['continuous'].append(combat_run(cid,level,seconds=1200,seed=seed))
            for seed in (17,41,73):
                result['dedicated'].append(combat_run(cid,22,seconds=1200,seed=seed,style='dedicated'))
                for equipment in ('common','legendary'):
                    result['geared'].append(combat_run(cid,50,start=480,seed=seed,equipment=equipment))
            save()
            print(f'{cid}: continuous, dedicated and geared campaigns saved',flush=True)
        result['completed']=True
        save()
        print(out/f'{args.tag}.json',flush=True)
        return
    for start in (0,30,60,90,120,180,240,360,480,600,1200,1800):
        rules=difficulty_at(start)
        result['monster_curve'][start]=dict(spawn_interval=rules['spawn_interval'],cap=rules['cap'],
            monsters={kind:monster_stats(kind,rules) for kind in SETTINGS['monsters']})
    for cid in args.characters:
        for level in LEVELS:
            for distance in (50,100,220):
                for count in (1,6):
                    for pickups in ((0,) if args.quick else (0,30,100)):
                        result['labs'].append(damage_lab(cid,level,distance,count,pickups))
            for equipment in ('common','legendary'):
                result['labs'].append(damage_lab(cid,level,100,6,0,equipment=equipment))
        save()
        print(f'{cid}: damage labs saved',flush=True)
    for cid in args.characters:
        for level in LEVELS:
            for start in (0,120,480):
                for seed in ((17,) if args.quick else (17,41,73)):
                    result['runs'].append(combat_run(cid,level,start,120,seed))
            if not args.quick and level in args.pressure_levels:
                result['pressure'].append(combat_run(cid,level,0,1800,17,protected=True))
        save()
        print(f'{cid}: survival and pressure runs saved',flush=True)
    result['completed']=True
    save()
    print(out/f'{args.tag}.json',flush=True)


if __name__=='__main__':main()
