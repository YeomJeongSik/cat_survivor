import unittest
from tools.measure_balance import build,damage_lab,combat_run,gear,quantiles
from game.skills import CATALOG,budget,validate_skills


class BalanceMeasurementTests(unittest.TestCase):
    def test_builds_obey_points_and_prerequisites(self):
        common=[]
        for cid in CATALOG:
            for level in (1,10,22,50):
                character=build(cid,level)
                self.assertEqual(validate_skills(cid,character['skills'])+character['skill_points'],budget(level))
                if level==50:self.assertEqual(character['skill_points'],0)
            common.append({n['id']:build(cid,22)['skills'].get(n['id'],0)
                           for n in CATALOG[cid] if n['group']=='common'})
        self.assertTrue(all(ranks==common[0] for ranks in common))

    def test_real_auto_cooldown_and_range_are_used(self):
        close=damage_lab('baby',1,distance=50,seconds=6)
        far=damage_lab('baby',1,distance=220,seconds=6)
        self.assertAlmostEqual(close['damage'],1.2,places=6)
        self.assertEqual(close['hits'],3)
        self.assertEqual(far['damage'],0)

    def test_growth_and_area_targets_are_distinct_measurements(self):
        single=damage_lab('baby',1,distance=50,seconds=6)
        crowd=damage_lab('baby',1,distance=50,count=6,seconds=6)
        grown=damage_lab('baby',1,distance=50,pickups=100,seconds=6)
        self.assertAlmostEqual(crowd['damage'],single['damage']*6,places=6)
        self.assertGreater(grown['damage'],single['damage'])

    def test_short_run_does_not_fabricate_exp_or_ignore_damage(self):
        run=combat_run('baby',1,seconds=1)
        self.assertFalse(run['protected'])
        self.assertEqual(run['kills'],sum(run['kills_by_species'].values()))
        self.assertLessEqual(run['elapsed'],1.001)
        self.assertIn('p99',run['model_frame_ms'])

    def test_three_slot_gear_and_percentiles(self):
        self.assertEqual(gear('none'),{})
        self.assertAlmostEqual(gear('common')['basic_reduction'],.05)
        self.assertGreater(gear('legendary')['extra_specials'],0)
        self.assertEqual(quantiles(list(range(1,101)))['p95'],95)


if __name__=='__main__':unittest.main()
