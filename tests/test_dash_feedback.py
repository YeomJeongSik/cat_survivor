import copy
import unittest

from game.model import World,Enemy,BALANCE
from test_skills_combat import arena


class DashFeedbackTests(unittest.TestCase):
    def contact_world(self,character='nabi',skills=None):
        world=arena(character,skills or {'hp':1,'dash':1})
        enemy=Enemy(world.cat.x,world.cat.y+24,species='bee',state='TARGET_LOCK',spawn_grace=0)
        world.enemies=[enemy]
        def follow(enemy,dt):enemy.x,enemy.y=world.cat.x,world.cat.y+24
        world.update_enemy=follow
        return world

    def test_repeated_dash_input_queues_available_charges_and_never_opens_contact_gap(self):
        world=self.contact_world(skills={'hp':1,'dash':2})
        world.dash({'right'});world.update(.1)
        recovery=world.cat.dash_cd
        world.dash({'left'});world.dash({'right'})
        for _ in range(10):world.dash({'right'})
        self.assertEqual(world.cat.dash_queue,[-1,1])
        self.assertEqual(world.cat.dash_cd,recovery)
        world.update(.45)
        self.assertEqual(world.events.count('dash'),3)
        self.assertEqual(world.cat.hp,3)
        self.assertEqual(world.cat.dash_charges,0)
        self.assertFalse(world.cat.dash_queue)
        self.assertAlmostEqual(world.cat.dash_cd,BALANCE['dash_cooldown']-world.time)
        for _ in range(20):
            world.dash({'right'});world.update(.01)
        self.assertEqual(world.cat.hp,2)
        self.assertEqual(world.cat.dash_guard,0)
        self.assertEqual(world.events.count('hurt'),1)

    def test_a_short_gap_between_separate_dashes_is_protected(self):
        world=self.contact_world()
        world.dash({'right'});world.update(.2)
        self.assertEqual(world.cat.dash_left,0)
        self.assertGreater(world.cat.dash_guard,0)
        self.assertEqual(world.cat.hp,3)
        world.dash({'left'});world.update(.2)
        self.assertEqual(world.cat.hp,3)
        world.update(BALANCE['dash_invincible_tail']+.02)
        self.assertEqual(world.cat.hp,2)

    def test_pause_freezes_queue_guard_and_movement_and_does_not_shorten_hurt_immunity(self):
        world=self.contact_world()
        world.cat.invincible=1
        world.dash({'right'});world.dash({'left'})
        self.assertEqual(world.cat.invincible,1)
        world.pause();before=copy.deepcopy(world.cat)
        world.update(5);self.assertEqual(world.cat,before)
        world.pause();world.update(3);world.update(.2)
        self.assertEqual(world.events.count('dash'),2)
        self.assertEqual(world.cat.facing,-1)
        self.assertGreater(world.cat.invincible,.79)

    def test_ninja_special_cancels_ordinary_dash_buffer_and_guard(self):
        world=arena('ninja',{'unlock':1,'dash':1})
        world.dash({'right'});world.dash({'left'})
        world.cat.pierce_charges=1;world.aim=(1000,world.cat.y+26)
        world.shoot(True)
        self.assertFalse(world.cat.dash_queue)
        self.assertEqual(world.cat.dash_guard,0)
        world.update(.2)
        self.assertIsNone(world.lunge)
        enemy=Enemy(world.cat.x,world.cat.y+24,species='bee',state='TARGET_LOCK',spawn_grace=0)
        world.enemies=[enemy];hp=world.cat.hp
        world.update(.001)
        self.assertEqual(world.cat.hp,hp-1)

    def test_baby_cooldown_progress_uses_real_interval_boost_and_pause(self):
        for rank in (0,3):
            world=arena('baby',{'unlock':1,'interval':rank})
            interval=world.stats['interval']
            world.update(interval/2)
            self.assertAlmostEqual(world.howl_progress/interval,.5)
            world.pause();world.update(5)
            self.assertAlmostEqual(world.howl_progress/interval,.5)
            world.pause();world.update(3)
            world.cat.pierce_charges=1;world.shoot(True)
            world.update(.5)
            self.assertAlmostEqual(world.howl_progress,interval/2+.5*world.stats['boost_speed'])
            until_howl=(interval-world.howl_progress)/world.stats['boost_speed']
            world.update(until_howl+.01)
            self.assertLess(world.howl_progress,.1)
            self.assertTrue(world.pulses)


if __name__=='__main__':unittest.main()
