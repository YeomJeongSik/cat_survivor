import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from game.model import ROOT, World
from game.skills import CATALOG, combat_stats, upgrade, validate_skills
from game.storage import Store


class DoubleJumpTests(unittest.TestCase):
    def test_every_character_starts_with_two_jumps_and_upgrades_to_three(self):
        for key in CATALOG:
            for ranks, maximum in (({},2),({'dash':1,'jump':1},3)):
                with self.subTest(character=key,ranks=ranks):
                    world=World(character_id=key,skills=ranks)
                    for _ in range(maximum):world.jump()
                    world.cat.vy=123
                    world.jump()
                    self.assertEqual((world.cat.jumps_used,world.cat.vy),(maximum,123))
                    self.assertEqual(world.stats['jumps'],maximum)

    def test_freed_two_points_buy_fourth_special_cooldown_rank(self):
        for key,nodes in CATALOG.items():
            jump=next(n for n in nodes if n['id']=='jump')
            self.assertEqual(jump['costs'],[2])
            c=dict(skill_points=2,skills={'unlock':1,'cost':3})
            upgrade(key,c,'cost')
            self.assertEqual(c['skill_points'],0)
            self.assertAlmostEqual(combat_stats(key,c['skills'])['special_cooldown'],
                                   combat_stats(key,{})['special_cooldown']*.88)
            self.assertEqual(sum(sum(n['costs']) for n in nodes),100)

    def test_old_jump_investments_refund_once_and_preserve_original_save(self):
        for rank in (0,1,2):
            with self.subTest(rank=rank), tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
                store=Store(folder)
                c=store.profile['characters']['nabi']
                c.update(level=10,skill_points=18-3-2*rank,skills={'dash':1,'jump':rank})
                c.pop('jump_base')
                store.write('profile.json',store.profile)
                path=Path(folder)/'profile.json'
                original=path.read_bytes()
                loaded=Store(folder)
                c=loaded.profile['characters']['nabi']
                self.assertEqual(c['skills'].get('jump',0),max(0,rank-1))
                self.assertEqual(c['skill_points'],18-3-2*rank+(2 if rank else 0))
                self.assertEqual(c['skill_points']+validate_skills('nabi',c['skills']),18)
                self.assertEqual(path.read_bytes(),original)
                before=copy.deepcopy(c)
                loaded.save_profile()
                self.assertEqual((Path(folder)/'profile.before-double-jump.json').read_bytes(),original)
                self.assertEqual(Store(folder).profile['characters']['nabi'],before)

    def test_refund_and_pending_upgrade_recover_after_profile_write_failure(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            store=Store(folder)
            c=store.profile['characters']['nabi']
            c.update(level=10,skill_points=11,skills={'dash':1,'jump':2})
            c.pop('jump_base')
            store.write('profile.json',store.profile)
            migrated=Store(folder)
            write=migrated.write
            def fail(name,value):
                if name=='profile.json':raise OSError('disk full')
                write(name,value)
            args=dict(character_id='nabi',skill_id='hp')
            with patch.object(migrated,'write',side_effect=fail):
                with self.assertRaises(OSError):migrated.transact('upgrade_skill',args,'upgrade')
            recovered=Store(folder)
            recovered.transact('upgrade_skill',args,'upgrade')
            c=recovered.profile['characters']['nabi']
            self.assertEqual((c['skill_points'],c['skills']),(12,{'dash':1,'jump':1,'hp':1}))
            self.assertFalse(recovered.pending)


if __name__=='__main__':unittest.main()
