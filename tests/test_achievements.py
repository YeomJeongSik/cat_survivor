import copy
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from game.achievements import ACHIEVEMENTS, can_claim, details, metric_value, progress, ordered_achievements, claimed
from game.model import World, Enemy
from game.rewards import grow_character, initial_character, level_cost, validate_progress
from game.skills import CATALOG, validate_skills
from game.storage import Store
from test_rewards import dead_world, headless_app


class AchievementTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.folder.cleanup)
        self.store=Store(self.folder.name)

    def achievement(self,key):
        return next(a for a in ACHIEVEMENTS if a['id']==key)

    def test_order_is_ready_then_in_progress_then_claimed_and_stable_within_groups(self):
        profile=self.store.profile
        profile['stats'].update(kills=100,bee=30)
        profile['claimed_achievements']['first_hunt']={'character_id':'nabi','exp':60,'gold':30}
        groups=[[],[],[]]
        for achievement in ACHIEVEMENTS:
            groups[0 if can_claim(profile,achievement) else 2 if claimed(profile,achievement) else 1].append(achievement)
        self.assertTrue(all(groups))
        self.assertEqual(ordered_achievements(profile),groups[0]+groups[1]+groups[2])
        self.store.transact('claim_achievement',dict(achievement_id='repeat_hunt',character_id='nabi',stage=1),'order-repeat')
        ordered=ordered_achievements(self.store.profile)
        self.assertEqual(ordered[-1]['id'],'first_hunt')
        repeat=self.achievement('repeat_hunt')
        self.assertFalse(claimed(self.store.profile,repeat))
        self.assertFalse(can_claim(self.store.profile,repeat))
        self.assertLess(ordered.index(repeat),len(ordered)-1)

    def test_click_claims_immediately_and_plays_only_after_successful_retry(self):
        self.store.profile['stats']['kills']=1
        self.store.save_profile()
        app=headless_app(self.store,None);app.enter_lobby();app.lobby.open(app,'achievements')
        before=copy.deepcopy(self.store.profile)
        write=self.store.write
        def fail(name,value):
            if name=='profile.json':raise OSError('disk full')
            write(name,value)
        with patch.object(self.store,'write',side_effect=fail):
            app.lobby.action(app,('claim','first_hunt'))
        self.assertEqual(self.store.profile,before)
        app.audio.play.assert_not_called()
        self.assertTrue(self.store.pending)
        app.lobby.operate(app)
        self.assertIsNone(app.lobby.confirm)
        self.assertEqual(self.store.profile['gold'],before['gold']+30)
        app.audio.play.assert_called_once_with('unlock')
        app.lobby.operate(app);app.lobby.action(app,('claim','first_hunt'))
        app.audio.play.assert_called_once_with('unlock')
        self.assertEqual(Store(self.folder.name).profile['gold'],before['gold']+30)

    def test_successful_click_needs_no_confirmation(self):
        self.store.profile['stats']['kills']=1
        app=headless_app(self.store,None);app.enter_lobby();app.lobby.open(app,'achievements')
        app.lobby.action(app,('claim','first_hunt'))
        self.assertIsNone(app.lobby.confirm)
        self.assertEqual(self.store.profile['gold'],30)
        self.assertIn('first_hunt',self.store.profile['claimed_achievements'])
        app.audio.play.assert_called_once_with('unlock')

    def test_repeat_requires_more_new_kills_and_increases_both_rewards(self):
        achievement=self.achievement('repeat_hunt')
        self.store.profile['stats']['kills']=100
        first=self.store.transact('claim_achievement',dict(achievement_id='repeat_hunt',character_id='nabi',stage=1),'hunt-1')
        self.assertEqual((first['exp'],first['gold']),(300,60))
        self.assertEqual(self.store.transact('claim_achievement',dict(achievement_id='repeat_hunt',character_id='nabi',stage=1),'hunt-1'),first)
        profile=self.store.profile
        self.assertEqual(details(profile,achievement)['target'],200)
        self.assertEqual(progress(profile,achievement),0)
        profile['stats']['kills']=299
        self.assertFalse(can_claim(profile,achievement))
        profile['stats']['kills']=300
        before=copy.deepcopy(profile)
        with self.assertRaises(ValueError):
            self.store.transact('claim_achievement',dict(achievement_id='repeat_hunt',character_id='nabi',stage=1),'stale')
        self.assertEqual(self.store.profile,before)
        second=self.store.transact('claim_achievement',dict(achievement_id='repeat_hunt',character_id='nabi',stage=2),'hunt-2')
        self.assertEqual((second['exp'],second['gold']),(600,120))
        loaded=Store(self.folder.name)
        self.assertEqual(details(loaded.profile,achievement)['stage'],3)
        self.assertEqual(progress(loaded.profile,achievement),0)
        loaded.profile['stats']['kills']=600
        self.assertTrue(can_claim(loaded.profile,achievement))

    def test_repeat_failure_and_reopen_pay_and_advance_exactly_once(self):
        self.store.profile['stats']['runs']=3
        self.store.save_profile()
        args=dict(achievement_id='repeat_runs',character_id='nabi',stage=1)
        before=copy.deepcopy(self.store.profile)
        write=self.store.write
        def fail(name,value):
            if name=='profile.json':raise OSError('disk full')
            write(name,value)
        with patch.object(self.store,'write',side_effect=fail):
            with self.assertRaises(OSError):self.store.transact('claim_achievement',args,'retry')
        self.assertEqual(self.store.profile,before)
        loaded=Store(self.folder.name)
        result=loaded.transact('claim_achievement',args,'retry')
        after=copy.deepcopy(loaded.profile)
        self.assertEqual(loaded.transact('claim_achievement',args,'retry'),result)
        self.assertEqual(loaded.profile,after)
        self.assertEqual(details(loaded.profile,self.achievement('repeat_runs'))['stage'],2)

    def test_equipment_metrics_use_committed_history_even_after_sale(self):
        self.store.profile['gold']=10000
        result=self.store.transact('gacha',{'count':10},'draw-ten')
        self.store.transact('gacha',{'count':10},'draw-ten')
        item_id=result['items'][0]['id']
        self.assertEqual(metric_value(self.store.profile,'draws'),10)
        with patch('random.Random.random',return_value=0):
            self.store.transact('enhance',{'item_id':item_id},'enhance')
        self.assertEqual(metric_value(self.store.profile,'enhancements'),1)
        with patch('random.Random.random',return_value=.999999):
            failed=self.store.transact('enhance',{'item_id':item_id},'failed-enhance')
        self.assertFalse(failed['success'])
        self.assertEqual(metric_value(self.store.profile,'enhancements'),1)
        self.store.profile['items'] += [dict(id=key,definition='bell_common',enhancement=0,stacks=0,locked=False) for key in ('target','material')]
        self.store.transact('stack',{'item_id':'target','material_id':'material'},'stack')
        self.store.transact('stack',{'item_id':'target','material_id':'material'},'stack')
        self.assertEqual(metric_value(self.store.profile,'stacks'),1)
        self.store.transact('sell',{'item_id':item_id},'sell')
        loaded=Store(self.folder.name)
        self.assertEqual(metric_value(loaded.profile,'enhancements'),1)
        self.assertGreaterEqual(metric_value(loaded.profile,'collection'),1)
        self.assertTrue(can_claim(loaded.profile,self.achievement('first_draw')))
        self.assertTrue(can_claim(loaded.profile,self.achievement('first_enhance')))
        # Old single-draw receipts did not have a count field.
        loaded.profile['transactions']['old']={'operation':'gacha','args':{},'result':{'message':'old'}}
        self.assertEqual(metric_value(loaded.profile,'draws'),11)

    def test_skill_achievements_measure_point_cost_not_node_ranks(self):
        for key,nodes in CATALOG.items():
            self.store.profile['characters'][key]=dict(level=50,exp=0,skill_points=0,
                skills={node['id']:len(node['costs']) for node in nodes})
        profile=self.store.profile
        self.assertEqual(metric_value(profile,'character_skills'),100)
        self.assertEqual(metric_value(profile,'skills'),500)
        self.assertTrue(can_claim(profile,self.achievement('skill_master')))
        self.assertTrue(can_claim(profile,self.achievement('all_friends')))
        self.assertTrue(any(validate_skills(key,c['skills'])>sum(c['skills'].values()) for key,c in profile['characters'].items()))

    def test_stats_only_change_once_on_settlement_and_claimed_rewards_stay_claimed(self):
        world=dead_world();world.run_kills['bee']=100
        self.assertFalse(can_claim(self.store.profile,self.achievement('repeat_hunt')))
        self.store.settle(world);self.store.settle(world)
        self.assertEqual(self.store.profile['stats']['runs'],1)
        self.assertEqual(self.store.profile['stats']['kills'],100)
        self.store.profile['claimed_achievements']['bee_hunter']={'character_id':'nabi','exp':120,'gold':0}
        self.store.save_profile()
        loaded=Store(self.folder.name)
        self.assertFalse(can_claim(loaded.profile,self.achievement('bee_hunter')))
        loaded.profile['claimed_achievements']['repeat_hunt']={'count':True}
        with self.assertRaises(ValueError):validate_progress(loaded.profile)

    def test_growth_is_fast_early_but_accelerates_and_old_progress_remains_valid(self):
        self.assertEqual([level_cost(i) for i in (1,10,20,30,40,49)],[100,730,2380,5030,8680,12820])
        self.assertGreater(level_cost(40)-level_cost(39),level_cost(10)-level_cost(9))
        self.assertEqual(Enemy(0,0,species='bee').exp_reward,3)
        self.assertEqual(Enemy(0,0,species='snake').exp_reward,9)
        # 34 early bees now reach Lv.2; the old reward needed 100.
        self.assertEqual(grow_character(initial_character(),34*3)['character']['level'],2)
        self.store.profile['characters']['nabi'].update(level=30,exp=824.5,skill_points=58)
        self.store.save_profile()
        loaded=Store(self.folder.name)
        self.assertEqual(loaded.profile['characters']['nabi'],self.store.profile['characters']['nabi'])
        self.assertTrue(all(level_cost(i)>=100+25*(i-1) for i in range(1,50)))

    def test_damage_feedback_requires_actual_damage_freezes_on_pause_and_ends(self):
        world=World();world.next_spawn_at=math.inf;world.items=[]
        hp=world.cat.hp
        world.update_enemy=lambda enemy,dt:None
        enemy=Enemy(world.cat.x,world.cat.y+24,species='bee',spawn_grace=0)
        world.enemies=[enemy]
        world.cat.invincible=.2
        world.tick(.001,set())
        self.assertEqual((world.cat.hp,world.cat.hurt_left),(hp,0))
        world.cat.invincible=0
        world.tick(.001,set())
        self.assertEqual((world.cat.hp,world.cat.hurt_left),(hp-1,.65))
        world.tick(.01,set())
        self.assertEqual(world.cat.hp,hp-1)
        left=world.cat.hurt_left
        world.pause();world.update(2)
        self.assertEqual(world.cat.hurt_left,left)
        world.pause();world.update(3);world.enemies=[];world.update(.7)
        self.assertEqual(world.cat.hurt_left,0)
        world.cat.hp=1;world.cat.invincible=0;world.enemies=[enemy]
        world.tick(.001,set());self.assertEqual(world.mode,'DYING')
        world.update(.7);self.assertEqual(world.cat.hurt_left,0)


if __name__=='__main__':unittest.main()
