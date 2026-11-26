import json
import math
import unittest
from game.intro import (cat_pose,lobby_cat_pose,lobby_cat_pivot,lobby_cat_point,leaf_pose,
                        title_part_angle,title_layer_geometry,TITLE_SCALE,ROOT,LEAF_COUNT)
from test_character_transparency import rgba_rows
from game.characters import CHARACTERS


class IntroTests(unittest.TestCase):
    def test_title_motion_is_smooth_and_ears_have_separate_rest_periods(self):
        for name,period,limit in [('tail',4.8,5),('ear_left',6.8,9),('ear_right',6.8,8)]:
            values=[title_part_angle(name,i/240) for i in range(1633)]
            self.assertGreater(max(values)-min(values),4)
            self.assertLessEqual(max(abs(v) for v in values),limit)
            self.assertLess(max(abs(a-b) for a,b in zip(values,values[1:])),.3)
            self.assertAlmostEqual(title_part_angle(name,.4),title_part_angle(name,.4+period))
        self.assertEqual(title_part_angle('base',2),0)
        self.assertNotEqual(title_part_angle('ear_left',1.5),title_part_angle('ear_right',1.5))
        self.assertEqual(title_part_angle('ear_left',3),0)

    def test_title_layers_keep_their_attachment_points_and_preserve_previous_art(self):
        folder=ROOT/'assets/menu'
        layers=json.loads((folder/'title_wordmark_v4/layers.json').read_text())['layers']
        self.assertEqual([v['name'] for v in layers],['tail','ear_left','ear_right','base'])
        for layer in layers:
            x,top,w,h,px,py=title_layer_geometry(layer)
            self.assertAlmostEqual(x+px,40+layer['pivot'][0]*TITLE_SCALE)
            self.assertAlmostEqual(top-py,565-layer['pivot'][1]*TITLE_SCALE)
            iw,ih,rows=rgba_rows(folder/'title_wordmark_v4'/f"{layer['name']}.png")
            self.assertAlmostEqual(w,iw*TITLE_SCALE)
            self.assertAlmostEqual(h,ih*TITLE_SCALE)
            self.assertTrue(all(a==0 for a in rows[0][3::4]))
        for version in (1,2,3):self.assertTrue((folder/f'title_wordmark_v{version}.png').exists())

    def test_lobby_cats_breathe_as_one_image_around_a_low_pivot(self):
        portraits=json.loads((ROOT/'assets/menu/lobby_cats_brush_v1.json').read_text())['portraits']
        self.assertEqual(set(portraits),set(CHARACTERS))
        for character,meta in portraits.items():
            with self.subTest(character=character):
                left,top,right,bottom=meta['body_box']
                iw,ih=meta['size']
                poses=[lobby_cat_pose(t/20,meta) for t in range(111)]
                for t,(x,y,w,h) in enumerate(poses):
                    scale=260/(bottom-top)
                    pivot_x,pivot_y=lobby_cat_pivot(meta)
                    self.assertAlmostEqual(x-w/2+pivot_x*w/iw,483)
                    self.assertAlmostEqual(y+h/2-pivot_y*h/ih,112+.08*260)
                    self.assertAlmostEqual(w,iw*scale)
                    self.assertAlmostEqual(x,poses[0][0])
                    self.assertLess(x+(right-iw/2)*w/iw,630)
                    self.assertGreater(x+(left-iw/2)*w/iw,352)
                self.assertTrue(all(math.isclose(a,b) for a,b in zip(poses[0],poses[-1])))
                self.assertNotEqual(poses[0],poses[20])
                self.assertTrue((ROOT/'assets/menu'/meta['image']).exists())
                foot_heights=[y+h/2-bottom*h/ih for x,y,w,h in poses]
                self.assertGreater(max(foot_heights)-min(foot_heights),.1)
                self.assertLess(max(foot_heights)-min(foot_heights),1.)
                for sway in (-1,1):
                    anchor=lobby_cat_point(1.375,meta,pivot_x,pivot_y,1.,sway)
                    self.assertAlmostEqual(anchor[0],483)
                    self.assertAlmostEqual(anchor[1],112+.08*260)

    def test_breathing_is_slow_periodic_and_keeps_paws_on_the_bench(self):
        box=json.loads((ROOT/'assets/menu/intro_brush_v1.json').read_text())['content_box']
        poses=[cat_pose(t/20,box) for t in range(111)]
        for x,y,w,h in poses:self.assertAlmostEqual(y-h/2,86)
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
        w,h,rows=rgba_rows(folder/'sleeping_cat_brush_v1.png')
        self.assertEqual((rows[0][3],rows[-1][-1]),(0,0))
        self.assertGreater(sum(a>=240 for row in rows for a in row[3::4]),100000)
        self.assertTrue((folder/'title_campus_clean_v2.png').exists())
        self.assertTrue((folder/'sleeping_cat_v1.png').exists())
        self.assertTrue((folder/'title_campus_evening_v1.png').exists())


if __name__=='__main__':unittest.main()
