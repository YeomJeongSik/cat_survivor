import copy
import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from game.model import World, Enemy, Item, ROOT
from game.rewards import initial_character, grow_character, level_cost, validate_progress
from game.skills import CATALOG, budget, upgrade, offer, validate_skills
from game.storage import Store
from game.combat import claw_arc,CLAW_CONTACT_MARGIN


def complete(character_id, group=None):
    character=initial_character()
    character.update(level=50,skill_points=100)
    nodes=[n for n in CATALOG[character_id] if group is None or n['group']==group]
    for _ in range(10):
        for n in nodes:
            if offer(character_id,character,n['id'])[0] is not None:
                upgrade(character_id,character,n['id'])
    return character


def arena(character='nabi',skills=None):
    w=World(character_id=character,skills=skills)
    w.next_spawn_at=math.inf
    w.items=[]
    w.spawn_food=lambda count:None
    w.update_enemy=lambda enemy,dt:None
    return w


def target(w,x=None,y=None,hp=20):
    e=Enemy(w.cat.x+50 if x is None else x,w.cat.y+26 if y is None else y,
            species='bee',max_hp=hp,spawn_grace=999)
    w.enemies.append(e)
    return e


class SkillsCombatTests(unittest.TestCase):
    def test_black_display_geometry_matches_actual_range_and_spread(self):
        for ranks in ({},complete('black')['skills']):
            for special in (False,True):
                for heading in (0,math.pi*.8):
                    w=arena('black',ranks)
                    radius=w.stats['special_radius' if special else 'radius']
                    spread=w.stats['special_angle' if special else 'angle']
                    reach=radius+CLAW_CONTACT_MARGIN;half=math.radians(spread)/2
                    x,y=w.cat.x,w.cat.y+26
                    arc=claw_arc(x,y,heading,radius,spread)
                    self.assertTrue(all(math.isclose(math.hypot(px-x,py-y),reach) for px,py in arc))
                    self.assertAlmostEqual(arc[0][0],x+math.cos(heading-half)*reach)
                    self.assertAlmostEqual(arc[-1][1],y+math.sin(heading+half)*reach)
                    checks=((reach-.5,heading,True),(reach+.5,heading,False),
                            (reach*.8,heading+half-.02,True),(reach*.8,heading+half+.02,False))
                    enemies=[(target(w,x=x+math.cos(a)*r,y=y+math.sin(a)*r),inside) for r,a,inside in checks]
                    w.claw((math.cos(heading),math.sin(heading)),w.attack_damage(special),radius,spread,special)
                    self.assertEqual(w.swings[-1][-1],spread)
                    for enemy,inside in enemies:self.assertEqual(enemy.hp<enemy.max_hp,inside)

    def test_all_trees_cost_100_and_are_fully_reachable(self):
        shared=[]
        for key in CATALOG:
            character=complete(key)
            self.assertEqual(character['skill_points'],0)
            self.assertEqual(validate_skills(key,character['skills']),100)
            shared.append([n for n in CATALOG[key] if n['group']=='common'])
        self.assertTrue(all(s==shared[0] for s in shared))

    def test_invalid_ranks_and_and_prerequisites_rejected(self):
        for ranks in ({'unknown':1},{'hp':True},{'hp':4},{'blood':1},{'reset':1}):
            with self.assertRaises(ValueError):validate_skills('ninja',ranks)
        c=initial_character()
        with self.assertRaises(ValueError):upgrade('nabi',c,'hp')
        self.assertEqual(c['skill_points'],0)

    def test_reset_requires_all_dedicated_ranks_and_unlocks_at_22(self):
        c=initial_character();c.update(level=21,skill_points=budget(21))
        nodes=[n for n in CATALOG['ninja'] if n['group']!='common' and n['id']!='reset']
        for _ in range(8):
            for n in nodes:
                if c['skills'].get(n['id'],0)<(3 if n['id']=='cost' else len(n['costs'])) and offer('ninja',c,n['id'])[0] is not None:upgrade('ninja',c,n['id'])
        self.assertEqual(c['skill_points'],3)
        self.assertIsNone(offer('ninja',c,'reset')[0])
        c['level']=22
        c['skill_points']+=2
        upgrade('ninja',c,'cost')
        upgrade('ninja',c,'reset')
        self.assertEqual(c['skill_points'],0)
        self.assertEqual(validate_skills('ninja',c['skills']),budget(22))

    def test_growth_preserves_skills_and_awards_100(self):
        c=initial_character();c.update(level=2,skill_points=2)
        upgrade('nabi',c,'hp')
        grown=grow_character(c,sum(level_cost(i) for i in range(2,50)))['character']
        self.assertEqual((grown['level'],grown['skill_points'],grown['skills']),(50,99,{'hp':1}))

    def test_pickups_are_consumed_while_attacks_are_ready(self):
        w=arena(skills={'unlock':1})
        for _ in range(5):
            w.items=[Item(w.cat.x,w.cat.y+18)]
            w.update(.01)
        self.assertEqual((w.cat.ammo,w.pickups,w.cat.pierce_charges),(1,5,1))
        self.assertFalse(w.items)
        w.shoot();self.assertEqual(w.cat.ammo,0)

    def test_both_automatic_characters_grow_without_left_click(self):
        for key in ('witch','baby'):
            w=arena(key)
            before=w.attack_damage()
            w.shoot()
            self.assertFalse(w.projectiles)
            for _ in range(100):w.collect_churu()
            self.assertEqual(w.cat.ammo,1)
            self.assertGreater(w.attack_damage(),before)

    def test_special_is_locked_regardless_of_pickups_or_ready_counter(self):
        w=arena()
        for _ in range(20):w.collect_churu()
        self.assertEqual(w.cat.pierce_charges,0)
        w.cat.pierce_charges=1
        w.shoot(True)
        self.assertFalse(w.projectiles)

    def test_black_delayed_strike_uses_new_origin_and_original_direction(self):
        w=arena('black',{'unlock':1,'double':1})
        origin=w.cat.x
        first=target(w,x=origin+50)
        second=target(w,x=origin+200)
        w.aim=(origin+500,w.cat.y+26)
        w.cat.pierce_charges=1;w.shoot(True)
        self.assertAlmostEqual(first.hp,first.max_hp-.8)
        w.cat.x+=140
        w.aim=(0,w.cat.y+26)
        w.update(.29)
        self.assertEqual(second.hp,second.max_hp)
        w.update(.02)
        self.assertAlmostEqual(second.hp,second.max_hp-.08)
        self.assertEqual(w.cat.pierce_charges,0)

    def test_rush_uses_no_ammo_and_stops_after_three_seconds(self):
        w=arena('black',{'unlock':1,'rush':1})
        w.cat.pierce_charges=1
        with patch.object(w,'chance',return_value=True):w.shoot(True)
        ammo=w.cat.ammo
        w.update(3.1)
        shots=w.events.count('shot')
        w.update(1)
        self.assertEqual(w.events.count('shot'),shots)
        self.assertEqual(w.cat.ammo,ammo)

    def test_volley_reaims_each_shot_and_survives_dash_and_hurt(self):
        w=arena('ninja')
        w.aim=(1000,w.cat.y+26);w.shoot()
        self.assertEqual(w.volley_left,2)
        w.aim=(0,w.cat.y+26)
        w.dash({'left'});w.cat.invincible=1
        w.update(.21)
        self.assertEqual(len(w.projectiles),2)
        self.assertGreater(w.projectiles[0].dx,0)
        self.assertLess(w.projectiles[1].dx,0)
        w.collect_churu();w.update(.21)
        self.assertEqual((len(w.projectiles),w.volley_left,w.cat.ammo),(3,0,0))

    def test_one_basic_cast_throws_three_shuriken_at_a_third_of_nabi_damage(self):
        for ranks in ({},{'basic_damage':3},{'attack':3,'basic_damage':2}):
            w=arena('ninja',ranks);nabi=arena('nabi',ranks)
            w.shoot();self.assertEqual(w.cat.ammo,0)
            w.collect_churu();self.assertEqual(w.cat.ammo,0)
            w.shoot();self.assertEqual(w.volley_left,2)
            w.update(.41)
            self.assertEqual((len(w.projectiles),w.volley_left,w.cat.ammo),(3,0,0))
            self.assertTrue(all(math.isclose(p.damage,nabi.attack_damage()/3) for p in w.projectiles))
            w.update(.5);self.assertEqual((len(w.projectiles),w.cat.ammo),(3,1))

    def test_larger_basics_and_visible_early_automatic_damage(self):
        for key in ('nabi','ninja'):
            w=arena(key);w.shoot()
            self.assertEqual(w.projectiles[0].scale,1.5)
        w=arena('black');self.assertEqual((w.stats['radius'],w.stats['angle']),(110,100))
        w=arena('witch');self.assertEqual(w.stats['radius'],112.5)
        target(w,x=w.cat.x+w.stats['radius'],hp=2);w.stats['period']=math.inf;w.update(.01)
        self.assertGreaterEqual(1-w.enemies[0].hp/w.enemies[0].max_hp,.09)
        w=arena('baby');e=target(w,x=w.cat.x,hp=2);w.update(3)
        self.assertGreaterEqual(1-e.hp/e.max_hp,.19)

    def test_ninja_holding_the_button_does_not_start_another_burst(self):
        w=arena('ninja');w.shoot();w.update(.9,{'shoot'})
        self.assertEqual((w.cat.ammo,w.volley_left,len(w.projectiles)),(1,0,3))
        w.shoot();self.assertEqual((w.cat.ammo,w.volley_left),(0,2))

    def test_only_successful_special_cancels_volley_and_preserves_ammo(self):
        w=arena('ninja',{'unlock':1})
        w.cat.pierce_charges=0;w.cat.special_cd=w.stats['special_cooldown']
        w.shoot();w.shoot(True)
        self.assertEqual(w.volley_left,2)
        w.cat.pierce_charges=1;w.cat.special_cd=0;w.shoot(True)
        self.assertEqual((w.volley_left,w.cat.ammo),(0,0))
        self.assertIsNotNone(w.lunge)

    def test_lunge_refunds_direct_kills_and_vulnerability_returns_at_destination(self):
        ranks=complete('ninja')['skills']
        w=arena('ninja',ranks)
        x=w.cat.x
        w.aim=(x+400,w.cat.y+26)
        dead=target(w,x=x+60,hp=.1)
        end=target(w,x=x+w.stats['dash_length'],hp=20)
        end.spawn_grace=0
        w.cat.pierce_charges=1;w.shoot(True)
        w.update(.06)
        self.assertEqual(w.cat.hp,w.max_hp)
        w.update(.07)
        self.assertIsNone(w.lunge)
        self.assertFalse(dead.alive)
        self.assertEqual(w.cat.pierce_charges,1)
        self.assertEqual(w.cat.hp,w.max_hp-1)

    def test_lunge_without_kill_does_not_refund(self):
        w=arena('ninja',complete('ninja')['skills'])
        target(w,hp=20)
        w.cat.pierce_charges=1;w.shoot(True);w.update(.2)
        self.assertEqual(w.cat.pierce_charges,0)

    def test_orbit_ramps_radius_and_speed_then_returns_faster(self):
        w=arena('witch',{'unlock':1})
        w.cat.pierce_charges=1;w.shoot(True)
        self.assertEqual(w.orbit_boost(),0)
        w.update(.5);self.assertAlmostEqual(w.orbit_boost(),.5)
        w.update(.5);self.assertAlmostEqual(w.orbit_boost(),1)
        w.update(2.875);self.assertAlmostEqual(w.orbit_boost(),.5)
        w.update(.125)
        self.assertIsNone(w.buff_start)
        self.assertAlmostEqual(math.hypot(w.orb_positions[0][0]-w.cat.x,w.orb_positions[0][1]-w.cat.y-26),112.5)

    def test_orb_has_per_orb_per_enemy_point_eight_cooldown(self):
        w=arena('witch')
        w.stats['period']=math.inf
        e=target(w,x=w.cat.x+w.stats['radius'])
        w.update(.01);hp=e.hp
        w.update(.78);self.assertEqual(e.hp,hp)
        w.update(.03);self.assertLess(e.hp,hp)

    def test_witch_starts_with_four_gains_one_per_rank_and_special_doubles_temporarily(self):
        for rank in range(4):
            w=arena('witch',{'orbs':rank,'unlock':1})
            ordinary=4+rank
            self.assertEqual(w.stats['orbs'],ordinary)
            w.stats['period']=math.inf;w.stats['boost_range']=1
            w.update(.01);positions=list(w.orb_positions)
            self.assertEqual(len(positions),ordinary)
            w.cat.pierce_charges=1;w.shoot(True);w.update(.01)
            self.assertEqual(len(w.orb_positions),ordinary*2)
            self.assertEqual(w.orb_positions[:ordinary],positions)
            self.assertEqual(w.stats['orbs'],ordinary)
            w.pause();before=list(w.orb_positions);w.update(1)
            self.assertEqual(w.orb_positions,before)
            w.pause();w.update(3);w.update(w.stats['duration'])
            self.assertIsNone(w.buff_start)
            self.assertEqual(w.orb_positions,positions)

    def test_temporary_orbs_do_not_sweep_through_enemies_when_count_changes(self):
        w=arena('witch',{'unlock':1})
        w.stats['period']=math.inf;w.stats['boost_range']=1
        w.update(.01)
        count=w.stats['orbs'];radius=w.stats['radius']
        old,new=math.tau/count,math.pi/count
        e=target(w,x=w.cat.x+radius*(math.cos(old)+math.cos(new))/2,
                 y=w.cat.y+26+radius*(math.sin(old)+math.sin(new))/2)
        w.cat.pierce_charges=1;w.shoot(True);w.update(.01)
        self.assertEqual(e.hp,e.max_hp)
        self.assertEqual(len(w.orb_positions),count*2)
        w.update(w.stats['duration'])
        self.assertEqual(e.hp,e.max_hp)
        self.assertEqual(len(w.orb_positions),count)

    def test_witch_pickup_growth_stacks_with_skills_and_special_then_resets(self):
        w=arena('witch',{'orbs':1,'unlock':1})
        w.stats['period']=math.inf;w.stats['boost_range']=1
        for count in range(1,21):
            w.items=[Item(w.cat.x,w.cat.y+18)]
            w.update(.01)
            w.update(.01)
            self.assertEqual(len(w.orb_positions),5+count//10)
        self.assertEqual(w.stats['orbs'],5)
        self.assertEqual(w.pickups,20)
        w.cat.pierce_charges=1;w.shoot(True);w.update(.01)
        self.assertEqual(len(w.orb_positions),14)
        for _ in range(10):w.collect_churu()
        w.update(.01)
        self.assertEqual(len(w.orb_positions),16)
        w.pause();w.update(5)
        self.assertEqual(w.bonus_orbs,3)
        w.pause();w.update(3);w.update(w.stats['duration'])
        self.assertEqual(len(w.orb_positions),8)
        w.cat.hp=0;w.begin_death()
        self.assertEqual(w.bonus_orbs,0)
        self.assertFalse(w.orb_positions)
        fresh=arena('witch',{'orbs':1,'unlock':1})
        fresh.update(.01)
        self.assertEqual((fresh.pickups,len(fresh.orb_positions)),(0,5))

    def test_witch_growth_does_not_sweep_old_paths_or_reset_hit_cooldown(self):
        w=arena('witch')
        w.stats['period']=math.inf
        contact=target(w,x=w.cat.x+w.stats['radius'])
        count=w.stats['orbs'];radius=w.stats['radius']
        old,new=math.tau*(count-1)/count,math.tau*(count-1)/(count+1)
        between=target(w,x=w.cat.x+radius*(math.cos(old)+math.cos(new))/2,
                       y=w.cat.y+26+radius*(math.sin(old)+math.sin(new))/2)
        w.update(.01);hp=contact.hp
        for _ in range(10):w.collect_churu()
        w.update(.01)
        self.assertEqual(contact.hp,hp)
        self.assertEqual(between.hp,between.max_hp)
        self.assertEqual(len(w.orb_positions),5)

    def test_witch_orb_cap_prevents_overlap_even_during_max_level_special(self):
        for ranks in ({'unlock':1},complete('witch')['skills']):
            w=arena('witch',ranks)
            for _ in range(1000):w.collect_churu()
            w.update(.01)
            self.assertEqual(len(w.orb_positions),8)
            self.assertEqual(w.bonus_orbs,8-w.stats['orbs'])
            positions=list(w.orb_positions)
            rewards=(w.run_exp,w.run_gold)
            damage=w.attack_damage()
            for _ in range(10):w.collect_churu()
            self.assertEqual(w.orb_positions,positions)
            self.assertEqual(w.pickups,1010)
            self.assertGreater(w.run_exp,rewards[0])
            self.assertGreater(w.run_gold,rewards[1])
            self.assertGreater(w.attack_damage(),damage)
            w.cat.pierce_charges=1;w.shoot(True)
            # Include the minimum-radius start, expansion, return and expiry.
            for dt in (.000001,.5,.5,w.stats['duration']-1.25,.125,.125):
                w.update(dt)
                self.assertEqual(len(w.orb_positions),16 if w.buff_start is not None else 8)
                minimum=min(math.dist(a,b) for i,a in enumerate(w.orb_positions)
                            for b in w.orb_positions[i+1:])
                self.assertGreaterEqual(minimum,28)
            self.assertIsNone(w.buff_start)

    def test_churu_does_not_give_other_characters_orbs(self):
        for key in ('nabi','black','ninja','baby'):
            w=arena(key)
            for _ in range(20):w.collect_churu()
            w.update(.01)
            self.assertEqual(w.bonus_orbs,0)
            self.assertFalse(w.orb_positions)

    def test_baby_double_howl_tracks_position_but_snapshots_damage(self):
        w=arena('baby',{'double':1})
        first=target(w,x=w.cat.x)
        w.update(w.stats['interval'])
        self.assertAlmostEqual(first.hp,first.max_hp-.4)
        w.cat.x+=250
        second=target(w,x=w.cat.x)
        for _ in range(100):w.collect_churu()
        w.update(.31)
        self.assertAlmostEqual(second.hp,second.max_hp-.04)

    def test_pause_and_death_stop_delayed_and_automatic_attacks(self):
        w=arena('baby',{'double':1})
        e=target(w,x=w.cat.x)
        w.update(w.stats['interval']);hp=e.hp
        w.pause();w.update(20)
        self.assertEqual(e.hp,hp)
        w.pause();w.update(3)
        w.cat.hp=0;w.begin_death();w.update(10)
        self.assertEqual(e.hp,hp)
        self.assertFalse(w.delayed)

    def test_infection_cannot_chain_or_refund(self):
        w=arena('ninja',{'infection':1,'basic_damage':1})
        first=target(w,x=w.cat.x+60)
        second=target(w,x=w.cat.x+100)
        third=target(w,x=w.cat.x+140)
        w.aim=(1000,w.cat.y+26);w.shoot()
        with patch.object(w,'chance',side_effect=lambda value:value==w.stats['infection']):w.update(.4)
        self.assertLess(second.hp,second.max_hp)
        self.assertEqual(third.hp,third.max_hp)
        self.assertEqual(w.cat.pierce_charges,0)

    def test_common_healing_interval_and_full_hp_cap(self):
        ranks={'hp':1,'leech':1,'regen':1,'blood':1}
        for key in CATALOG:
            w=arena(key,ranks);e=target(w)
            w.cat.hp=1
            with patch.object(w,'chance',side_effect=lambda value:value==w.stats['leech']):
                w.hit_enemy(e,.01);w.hit_enemy(e,.01)
                self.assertEqual(w.cat.hp,2)
                w.time+=3;w.hit_enemy(e,.01)
                self.assertEqual(w.cat.hp,3)


class SkillSaveTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'tests')
        self.addCleanup(self.temp.cleanup)
        self.store=Store(self.temp.name)

    def test_upgrade_failure_retries_once_and_other_character_is_independent(self):
        self.store.profile['characters']['nabi'].update(level=2,skill_points=2)
        self.store.profile['characters']['black']=initial_character()
        self.store.save_profile()
        before=copy.deepcopy(self.store.profile)
        write=self.store.write
        def fail(name,value):
            if name=='profile.json':raise OSError('disk full')
            write(name,value)
        args=dict(character_id='nabi',skill_id='hp')
        with patch.object(self.store,'write',side_effect=fail):
            with self.assertRaises(OSError):self.store.transact('upgrade_skill',args,'rank-one')
        self.assertEqual(self.store.profile,before)
        loaded=Store(self.temp.name)
        loaded.transact('upgrade_skill',args,'rank-one')
        loaded.transact('upgrade_skill',args,'rank-one')
        self.assertEqual(loaded.profile['characters']['nabi']['skills'],{'hp':1})
        self.assertEqual(loaded.profile['characters']['nabi']['skill_points'],1)
        self.assertEqual(loaded.profile['characters']['black']['skills'],{})

    def test_legacy_points_migrate_once_with_original_backup(self):
        p=copy.deepcopy(self.store.profile)
        p['characters']['nabi']=dict(level=50,exp=0,skill_points=50)
        self.store.write('profile.json',p)
        path=Path(self.temp.name)/'profile.json';original=path.read_bytes()
        loaded=Store(self.temp.name)
        self.assertEqual(loaded.profile['characters']['nabi']['skill_points'],100)
        self.assertEqual(path.read_bytes(),original)
        loaded.save_profile()
        self.assertEqual((Path(self.temp.name)/'profile.before-skills.json').read_bytes(),original)
        self.assertEqual(Store(self.temp.name).profile['characters']['nabi']['skill_points'],100)

    def test_legacy_pending_journal_fingerprint_remains_recoverable(self):
        legacy=copy.deepcopy(self.store.profile)
        legacy['characters']['nabi']=dict(level=10,exp=0,skill_points=9)
        legacy['gold']=2000
        self.store.write('profile.json',legacy)
        fingerprint=hashlib.sha256(json.dumps(legacy,sort_keys=True,ensure_ascii=False).encode('utf-8')).hexdigest()
        args={'character_id':'black'}
        self.store.write('pending_transaction.json',dict(id='old-buy',operation='buy_character',args=args,seed=1,base=fingerprint))
        loaded=Store(self.temp.name)
        self.assertNotIn('skills',loaded.profile['characters']['nabi'])
        loaded.transact('buy_character',args,'old-buy')
        self.assertEqual(loaded.profile['gold'],1500)
        self.assertEqual(loaded.profile['characters']['nabi']['skill_points'],18)
        self.assertFalse(loaded.pending)

    def test_invalid_saved_overallocation_is_rejected(self):
        self.store.profile['characters']['nabi']['skills']={'hp':3}
        with self.assertRaises(ValueError):validate_progress(self.store.profile)

    def test_first_transaction_after_migration_recovers_when_profile_write_fails(self):
        legacy=copy.deepcopy(self.store.profile)
        legacy['characters']['nabi']=dict(level=10,exp=0,skill_points=9)
        self.store.write('profile.json',legacy)
        loaded=Store(self.temp.name)
        write=loaded.write
        def fail(name,value):
            if name=='profile.json':raise OSError('disk full')
            write(name,value)
        args=dict(character_id='nabi',skill_id='hp')
        with patch.object(loaded,'write',side_effect=fail):
            with self.assertRaises(OSError):loaded.transact('upgrade_skill',args,'first-new-rank')
        recovered=Store(self.temp.name)
        recovered.transact('upgrade_skill',args,'first-new-rank')
        c=recovered.profile['characters']['nabi']
        self.assertEqual((c['skill_points'],c['skills']),(17,{'hp':1}))
        self.assertEqual(Store(self.temp.name).profile['characters']['nabi'],c)


if __name__=='__main__':unittest.main()
