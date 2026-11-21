import json
import math
import unittest
from game.intro import cat_pose,leaf_pose,ROOT,LEAF_COUNT
from test_character_transparency import rgba_rows


class IntroTests(unittest.TestCase):
    def test_breathing_is_slow_periodic_and_keeps_paws_on_the_bench(self):
        box=json.loads((ROOT/'assets/menu/intro_v2.json').read_text())['content_box']
        poses=[cat_pose(t/20,box) for t in range(111)]
        for x,y,w,h in poses:self.assertAlmostEqual(y-h/2,111)
        self.assertTrue(all(math.isclose(a,b) for a,b in zip(poses[0],poses[-1])))
        self.assertLess(max(p[3] for p in poses)/min(p[3] for p in poses),1.04)
        self.assertNotEqual(poses[0],poses[20])

    def test_leaves_drift_without_fast_visible_jumps(self):
        self.assertEqual(LEAF_COUNT,28)
        for i in range(LEAF_COUNT):
            first=leaf_pose(i,10);second=leaf_pose(i,11)
            self.assertNotEqual(first,second)
            if 0<first[1]<640 and 0<second[1]<640:
                self.assertLess(math.dist(first[:2],second[:2]),25)

    def test_cat_is_a_separate_alpha_asset_and_the_original_is_preserved(self):
        folder=ROOT/'assets/menu'
        w,h,rows=rgba_rows(folder/'sleeping_cat_v1.png')
        self.assertEqual((rows[0][3],rows[-1][-1]),(0,0))
        self.assertGreater(sum(a>=240 for row in rows for a in row[3::4]),100000)
        self.assertTrue((folder/'title_campus_clean_v2.png').exists())
        self.assertTrue((folder/'title_campus_evening_v1.png').exists())


if __name__=='__main__':unittest.main()
