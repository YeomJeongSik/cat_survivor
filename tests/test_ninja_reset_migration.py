import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from game.model import ROOT
from game.rewards import initial_character, validate_progress
from game.skills import CATALOG, budget
from game.storage import Store


def old_ninja(reset=True):
    ranks={n['id']:len(n['costs']) for n in CATALOG['ninja']
           if n['group']!='common' and n['id']!='reset'}
    ranks['cost']=3
    if reset:ranks['reset']=1
    character=initial_character()
    character.update(level=21,skills=ranks,skill_points=0 if reset else 3)
    return character


class NinjaResetMigrationTests(unittest.TestCase):
    def test_refund_once_preserves_other_skills_and_original_file(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            store=Store(folder)
            store.profile['characters']['ninja']=old_ninja()
            store.profile['gold']=123
            store.write('profile.json',store.profile)
            path=Path(folder)/'profile.json'
            original=path.read_bytes()
            loaded=Store(folder)
            character=loaded.profile['characters']['ninja']
            expected=old_ninja(False)
            self.assertEqual(character,expected)
            self.assertEqual(loaded.profile['gold'],123)
            self.assertEqual(path.read_bytes(),original)
            self.assertTrue(loaded.warnings)
            validate_progress(loaded.profile)
            loaded.save_profile()
            self.assertEqual((Path(folder)/'profile.before-ninja-reset.json').read_bytes(),original)
            self.assertEqual(Store(folder).profile['characters']['ninja'],expected)

    def test_valid_fourth_rank_is_not_refunded(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            store=Store(folder)
            character=old_ninja()
            character.update(level=22)
            character['skills']['cost']=4
            store.profile['characters']['ninja']=character
            store.write('profile.json',store.profile)
            self.assertEqual(Store(folder).profile['characters']['ninja'],character)

    def test_refund_recovers_pending_upgrade_after_save_failure(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            store=Store(folder)
            store.profile['characters']['ninja']=old_ninja()
            store.write('profile.json',store.profile)
            loaded=Store(folder)
            write=loaded.write
            def fail(name,value):
                if name=='profile.json':raise OSError('disk full')
                write(name,value)
            args=dict(character_id='ninja',skill_id='cost')
            with patch.object(loaded,'write',side_effect=fail):
                with self.assertRaises(OSError):loaded.transact('upgrade_skill',args,'retry-cost')
            recovered=Store(folder)
            recovered.transact('upgrade_skill',args,'retry-cost')
            character=recovered.profile['characters']['ninja']
            self.assertEqual(character['skills']['cost'],4)
            self.assertNotIn('reset',character['skills'])
            self.assertEqual(character['skill_points'],1)
            validate_progress(recovered.profile)

    def test_old_pending_final_upgrade_is_preserved_and_cancelled_without_spending(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            store=Store(folder)
            store.profile['characters']['ninja']=old_ninja(False)
            store.write('profile.json',store.profile)
            journal=dict(id='old-reset',operation='upgrade_skill',
                         args=dict(character_id='ninja',skill_id='reset'),seed=1,
                         base=store.fingerprint(store.profile))
            store.write('pending_transaction.json',journal)
            loaded=Store(folder)
            self.assertFalse(loaded.pending)
            self.assertEqual(loaded.profile['characters']['ninja'],old_ninja(False))
            self.assertEqual(loaded.read('pending_transaction.before-ninja-reset.json',{}),journal)
            self.assertFalse(Store(folder).pending)

    def test_invalid_save_is_not_laundered_by_refund(self):
        profile={'characters':{'ninja':old_ninja()}}
        profile['characters']['ninja']['skills']['ammo']=0
        original=copy.deepcopy(profile)
        self.assertFalse(Store.migrate_ninja_reset(profile))
        self.assertEqual(profile,original)


if __name__=='__main__':unittest.main()
