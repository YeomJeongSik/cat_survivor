import copy
import tempfile
import unittest
import wave
from array import array
from unittest.mock import Mock, patch

from game.app import App
from game.characters import CHARACTERS
from game.framework import scene_machine
from game.intro import Intro
from game.lobby import Lobby
from game.model import ROOT, World
from game.rewards import initial_character
from game.storage import Store
from game.time_skip import ANIMATION_SECONDS, unlocked


class TimeSkipTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory(dir=ROOT/'tests')
        self.addCleanup(folder.cleanup)
        self.store=Store(folder.name)
        self.store.profile['gold']=100
        self.app=App.__new__(App)
        scene_machine(self.app)
        self.app.store=self.store
        self.app.lobby=Lobby()
        self.app.intro=Intro()
        self.app.audio=Mock()
        self.app.keys=set()
        self.app.ui_clock=0.
        self.app.world_mouse=(0,0)
        self.app.start()

    def unlock(self, character_id='nabi'):
        w=World(character_id=character_id)
        w.time=90.01
        self.store.unlock_time_skip(w)

    def test_unlock_is_strictly_over_90_and_per_character_and_persistent(self):
        self.store.profile['characters']['black']=initial_character()
        w=World()
        w.time=90
        self.store.unlock_time_skip(w)
        self.assertFalse(unlocked(self.store.profile,'nabi'))
        w.time=90.01
        self.store.unlock_time_skip(w)
        reopened=Store(self.store.folder)
        self.assertTrue(unlocked(reopened.profile,'nabi'))
        self.assertFalse(unlocked(reopened.profile,'black'))

    def test_old_character_receipts_unlock_without_global_record(self):
        self.store.profile['settled_runs']={'old':dict(character_id='nabi',survival_time=90.1)}
        self.assertTrue(unlocked(self.store.profile,'nabi'))
        self.assertFalse(unlocked(self.store.profile,'ninja'))
        self.app.start()
        self.assertTrue(self.app.world.time_skip_offered)

    def test_app_saves_unlock_during_run_even_if_later_abandoned(self):
        w=self.app.world
        w.time=90.01
        self.app.update(0)
        self.assertTrue(unlocked(Store(self.store.folder).profile,'nabi'))
        self.assertFalse(w.time_skip_available)
        w.finish_run()
        self.app.start()
        self.assertTrue(self.app.world.time_skip_offered)

    def test_locked_insufficient_and_expired_presses_never_charge(self):
        self.app.use_time_skip()
        self.assertEqual(self.store.profile['gold'],100)
        self.unlock();self.app.start()
        self.store.profile['gold']=49
        self.app.use_time_skip()
        self.assertIsNone(self.app.world.time_skip_elapsed)
        self.assertEqual(self.store.profile['gold'],49)
        self.store.profile['gold']=100
        self.app.world.time=2
        self.app.use_time_skip()
        self.assertEqual(self.store.profile['gold'],100)

    def test_charge_once_no_spawns_or_damage_or_rewards_and_correct_resume(self):
        self.unlock();self.app.start()
        self.store.profile['gold']=50
        self.app.world.update(.3)
        w=self.app.world
        self.assertTrue(w.enemies)
        before=(w.cat.hp,w.run_exp,w.run_gold,len(w.enemies),len(w.items),copy.deepcopy(w.spawn_stats))
        self.app.use_time_skip();self.app.use_time_skip()
        self.assertEqual(self.store.profile['gold'],0)
        self.assertEqual(Store(self.store.folder).profile['gold'],0)
        with patch.object(w,'tick',side_effect=AssertionError('combat ran during skip')):
            for _ in range(18):w.update(ANIMATION_SECONDS/18)
            if w.time_skip_elapsed is not None:w.update(.000001)
        self.assertIsNone(w.time_skip_elapsed)
        self.assertEqual(w.time,90)
        self.assertEqual((w.cat.hp,w.run_exp,w.run_gold,len(w.enemies),len(w.items),w.spawn_stats),before)
        self.assertIn('clock_tick',w.events)
        self.assertEqual(w.rules['cap'],15)
        self.assertEqual(w.next_bandage_at,120)
        self.assertGreater(w.next_spawn_at,90)
        w.update(.1)
        self.assertGreater(w.time,90)

    def test_pause_freezes_animation_and_input_cannot_act(self):
        self.unlock();self.app.start();self.app.use_time_skip()
        w=self.app.world
        c=copy.deepcopy((w.cat.x,w.cat.y,w.cat.ammo,w.cat.dash_charges,w.cat.jumps_used))
        w.shoot();w.jump();w.dash({'right'})
        self.assertEqual((w.cat.x,w.cat.y,w.cat.ammo,w.cat.dash_charges,w.cat.jumps_used),c)
        w.pause();w.update(1)
        self.assertEqual((w.time,w.time_skip_elapsed),(0,0))
        w.pause();w.update(3.01)
        self.assertEqual(w.time,0)
        w.update(.5)
        self.assertGreater(w.time,0)

    def test_failed_payment_does_not_start_and_retry_debits_once(self):
        self.unlock();self.app.start()
        with patch.object(self.store,'_write_profile',side_effect=OSError('disk full')):
            self.app.use_time_skip()
        self.assertEqual(self.store.profile['gold'],100)
        self.assertIsNone(self.app.world.time_skip_elapsed)
        self.app.use_time_skip()
        self.assertEqual(self.store.profile['gold'],50)
        self.assertIsNotNone(self.app.world.time_skip_elapsed)

    def test_clock_asset_is_short_quiet_and_has_silent_edges(self):
        with wave.open(str(ROOT/'assets/audio/time_skip_v1/clock_tick.wav'),'rb') as stream:
            self.assertEqual((stream.getnchannels(),stream.getsampwidth(),stream.getframerate()),(1,2,22050))
            self.assertLess(stream.getnframes()/stream.getframerate(),.05)
            samples=array('h',stream.readframes(stream.getnframes()))
        self.assertEqual((samples[0],samples[-1]),(0,0))
        self.assertLess(max(abs(v) for v in samples),32767*.25)

    def test_every_character_can_unlock_and_skip_independently(self):
        for character_id in CHARACTERS:
            with self.subTest(character_id=character_id):
                self.store.profile['characters'].setdefault(character_id,initial_character())
                self.store.select_character(character_id)
                self.unlock(character_id)
                self.store.profile['gold']=50
                self.app.start()
                self.assertEqual(self.app.world.character_id,character_id)
                self.app.use_time_skip()
                self.app.world.update(ANIMATION_SECONDS)
                self.assertEqual(self.app.world.time,90)
                self.assertEqual(self.store.profile['gold'],0)
                self.assertFalse(self.app.world.enemies)


if __name__=='__main__':unittest.main()
