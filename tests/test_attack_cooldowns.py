import copy
import tempfile
import unittest

from game.model import ROOT
from game.skills import CATALOG,combat_stats,validate_skills
from game.storage import Store
from test_skills_combat import arena,complete,target


class AttackCooldownTests(unittest.TestCase):
    def test_full_upgrades_never_increase_attack_storage_and_preserve_dash(self):
        for key in CATALOG:
            base=combat_stats(key,{})
            upgraded=combat_stats(key,complete(key)['skills'])
            self.assertEqual((base['ammo'],base['stock'],upgraded['ammo'],upgraded['stock']),(1,1,1,1))
            self.assertEqual(upgraded['dashes'],3)
            self.assertLess(upgraded['special_cooldown'],base['special_cooldown'])
            if key in ('nabi','black','ninja','baby'):
                self.assertLess(upgraded['basic_cooldown'],base['basic_cooldown'])

    def test_manual_basic_and_special_recover_independently_and_cannot_stockpile(self):
        for key in ('nabi','black','ninja'):
            w=arena(key,{'unlock':1})
            w.shoot();basic=w.cat.ammo_cd
            self.assertEqual((w.cat.ammo,w.cat.pierce_charges),(0,1))
            w.shoot(True)
            self.assertEqual(w.cat.ammo_cd,basic)
            self.assertEqual(w.cat.special_cd,w.stats['special_cooldown'])
            w.update(basic+.01)
            self.assertEqual((w.cat.ammo,w.cat.pierce_charges),(1,0))
            special=w.cat.special_cd
            w.shoot()
            self.assertEqual(w.cat.special_cd,special)
            self.assertEqual(w.cat.ammo,0)
            w.update(special+.01)
            self.assertEqual((w.cat.ammo,w.cat.pierce_charges),(1,1))
            w.update(20)
            self.assertEqual((w.cat.ammo,w.cat.pierce_charges),(1,1))

    def test_churu_awards_loot_but_never_resets_either_cooldown(self):
        for key in CATALOG:
            w=arena(key,{'unlock':1})
            w.shoot();w.shoot(True)
            before=(w.cat.ammo,w.cat.ammo_cd,w.cat.pierce_charges,w.cat.special_cd)
            for _ in range(20):w.collect_churu()
            self.assertEqual((w.cat.ammo,w.cat.ammo_cd,w.cat.pierce_charges,w.cat.special_cd),before)
            self.assertEqual((w.run_exp,w.run_gold,w.pickups),(40,20,20))

    def test_pause_and_countdown_freeze_both_cooldowns(self):
        w=arena(skills={'unlock':1});w.shoot();w.shoot(True)
        before=(w.cat.ammo_cd,w.cat.special_cd)
        w.pause();w.update(10);self.assertEqual((w.cat.ammo_cd,w.cat.special_cd),before)
        w.pause();w.update(3);self.assertEqual((w.cat.ammo_cd,w.cat.special_cd),before)
        w.update(.1)
        self.assertAlmostEqual(w.cat.ammo_cd,before[0]-.1)
        self.assertAlmostEqual(w.cat.special_cd,before[1]-.1)

    def test_locked_special_does_not_charge_from_time_or_churu(self):
        w=arena()
        for _ in range(20):w.collect_churu()
        w.update(20)
        self.assertEqual(w.cat.pierce_charges,0)
        w.shoot(True);self.assertFalse(w.projectiles)

    def test_ninja_direct_kills_reset_special_cooldown_without_extra_storage(self):
        w=arena('ninja',complete('ninja')['skills'])
        w.cat.pierce_charges=0;w.cat.special_cd=5
        for _ in range(3):w.hit_enemy(target(w,hp=.1),1,refund=True)
        self.assertEqual((w.cat.pierce_charges,w.cat.special_cd),(1,0))

    def test_existing_invested_ranks_and_points_reload_unchanged(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            store=Store(folder)
            for key in CATALOG:store.profile['characters'][key]=complete(key)
            before=copy.deepcopy(store.profile['characters'])
            store.save_profile();loaded=Store(folder)
            self.assertEqual(loaded.profile['characters'],before)
            for key,c in before.items():self.assertEqual(validate_skills(key,c['skills']),100)


if __name__=='__main__':unittest.main()
