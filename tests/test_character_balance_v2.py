import unittest
from game.skills import combat_stats,COMBAT,CATALOG


class CharacterBalanceV2Tests(unittest.TestCase):
    def test_witch_has_more_initial_orbs_and_bounded_growth(self):
        base=combat_stats('witch',{})
        maximum=combat_stats('witch',{'orbs':3,'growth':3})
        self.assertEqual((base['hp'],base['orbs']),(2,4))
        self.assertEqual(maximum['orbs'],7)
        self.assertEqual(COMBAT['witch_max_orbs'],8)
        self.assertAlmostEqual(base['growth'],.0002)
        self.assertAlmostEqual(maximum['growth'],.00035)
        self.assertEqual(next(n['levels'] for n in CATALOG['witch'] if n['id']=='orbs'),
            ['기본 회전 구슬 5개','기본 회전 구슬 6개','기본 회전 구슬 7개'])

    def test_baby_is_sturdier_without_changing_base_damage(self):
        base=combat_stats('baby',{})
        maximum=combat_stats('baby',{'hp':3,'interval':3,'range':3})
        self.assertEqual((base['hp'],base['basic'],base['radius']),(4,.4,120))
        self.assertEqual(base['interval'],2)
        self.assertEqual(maximum['hp'],7)
        self.assertEqual(maximum['interval'],1.85)
        self.assertEqual(base['basic_cooldown'],base['interval'])
        self.assertEqual(maximum['basic_cooldown'],maximum['interval'])

    def test_other_characters_keep_their_base_hp_damage_and_cooldowns(self):
        for cid,damage,special in (('nabi',.5,6),('black',.6,6),('ninja',.5/3,8)):
            with self.subTest(character=cid):
                stats=combat_stats(cid,{})
                self.assertEqual(stats['hp'],2)
                self.assertAlmostEqual(stats['basic'],damage)
                self.assertEqual(stats['basic_cooldown'],.8)
                self.assertEqual(stats['special_cooldown'],special)


if __name__=='__main__':unittest.main()
