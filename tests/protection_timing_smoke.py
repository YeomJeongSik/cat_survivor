"""Measure real damage events under sustained contact, not assigned shield values."""
import json
import math
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.model import World,Enemy,BALANCE


def contact_world(character='nabi',bonuses=None):
    w=World(character_id=character,bonuses=bonuses,skills={'unlock':1})
    w.max_hp=w.cat.hp=100
    w.next_spawn_at=math.inf;w.items=[]
    e=Enemy(w.cat.x,w.cat.y+24,species='bee',spawn_grace=0)
    e.hp=e.max_hp=100000
    w.enemies=[e]
    # Keep the hazard in contact; isolate immunity from enemy movement and player auto-attacks.
    def follow(enemy,dt):enemy.x,enemy.y=w.cat.x,w.cat.y+24
    w.update_enemy=follow;w.update_combat=lambda dt:None
    w.hits=[];w.trace=[];tick=w.tick
    def traced(dt,keys):
        before=w.protection_left;hp=w.cat.hp
        tick(dt,keys)
        if w.cat.hp<hp:
            assert before<=dt+1e-8,('damage before protection expired',before,dt)
            w.hits.append(w.time)
        w.trace.append((w.time,w.cat.hp,w.protection_left,w.shield_opacity))
    w.tick=traced
    return w


def measure():
    results=[]
    for character in ('nabi','black','witch','ninja','baby'):
        for fps in (30,60,120,144):
            for label,bonus in (('hurt',{}),('hurt_equipment',{'hurt_guard':.1}),
                                ('dash',{}),('dash_equipment',{'dash_guard':.05})):
                w=contact_world(character,bonus)
                dash=label.startswith('dash')
                expected=(BALANCE['dash_duration']+BALANCE['dash_invincible_tail']+bonus.get('dash_guard',0)
                          if dash else BALANCE['invincible_seconds']+bonus.get('hurt_guard',0))
                if dash:w.dash({'right'})
                else:w.update(1/120)
                start=w.time
                for _ in range(math.ceil(3*fps)):w.update(1/fps)
                measured=w.hits[0]-start if dash else w.hits[1]-w.hits[0]
                assert expected-1e-8<=measured<=expected+1/120+1e-8,(label,character,fps,measured)
                assert all(b-a>=BALANCE['invincible_seconds']+bonus.get('hurt_guard',0)-1e-8
                           for a,b in zip(w.hits,w.hits[1:]))
                results.append(dict(character=character,case=label,fps=fps,configured=expected,measured=measured))
    w=contact_world('ninja');w.aim=(w.cat.x+300,w.cat.y+26)
    w.shoot(True);assert w.lunge is not None
    for _ in range(60):w.update(1/120)
    assert .12-1e-8<=w.hits[0]<=.12+1/120+1e-8,w.hits
    results.append(dict(character='ninja',case='special_lunge',fps=120,configured=.12,measured=w.hits[0]))
    w=contact_world();w.update(.01);left=w.protection_left
    w.pause();w.update(5);assert w.protection_left==left
    w.pause();w.update(3);assert w.protection_left==left
    results.append(dict(case='pause_and_resume_countdown',unchanged=True))
    # Slow/jittering render frames must still respect the same damage immunity.
    w=contact_world();w.update(.001)
    for _ in range(30):
        for dt in (.007,.021,.11,.25):w.update(dt)
    assert all(b-a>=1.1-1e-8 for a,b in zip(w.hits,w.hits[1:])),w.hits
    results.append(dict(case='jitter',hit_intervals=[b-a for a,b in zip(w.hits,w.hits[1:])]))
    out=ROOT/'output/protection_timing';out.mkdir(parents=True,exist_ok=True)
    (out/'measurements.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
    print('PROTECTION TIMING PASS:',len(results),'cases; sustained-contact damage, all characters, FPS, equipment, pause, jitter')
    for label in ('hurt','hurt_equipment','dash','dash_equipment','special_lunge'):
        rows=[r for r in results if r['case']==label]
        print(label,'configured',rows[0]['configured'],'measured',round(min(r['measured'] for r in rows),6),'-',round(max(r['measured'] for r in rows),6))


if __name__=='__main__':measure()
