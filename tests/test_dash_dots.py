import unittest
from game.cooldown_ui import dash_dots
from game.model import WORLD_WIDTH
from test_skills_combat import arena


class DashDotTests(unittest.TestCase):
    def test_full_stock_is_hidden_until_dash_is_used(self):
        w=arena('nabi',{'dash':2})
        self.assertFalse(dash_dots(w))
        w.dash({'right'})
        dots=dash_dots(w)
        self.assertEqual(len(dots),w.dash_max)
        self.assertEqual(sum(dot[2] for dot in dots),w.dash_max-1)
        self.assertEqual(dots[-1][3],0)
        w.update(w.dash_cooldown/2)
        self.assertAlmostEqual(dash_dots(w)[-1][3],.5)

    def test_only_next_missing_dot_shows_sequential_recovery(self):
        w=arena('nabi',{'dash':2})
        w.cat.dash_charges=0;w.cat.dash_cd=w.dash_cooldown/2
        dots=dash_dots(w)
        self.assertAlmostEqual(dots[0][3],.5)
        self.assertTrue(all(dot[3]==0 for dot in dots[1:]))
        w.update(w.cat.dash_cd+.01)
        dots=dash_dots(w)
        self.assertTrue(dots[0][2])
        self.assertGreater(dots[1][3],0)
        self.assertTrue(all(dot[3]==0 for dot in dots[2:]))

    def test_full_recovery_flashes_then_fades_and_hides(self):
        w=arena();w.dash({'right'})
        w.update(w.cat.dash_cd+.01)
        dots=dash_dots(w)
        self.assertTrue(dots and all(dot[2] for dot in dots))
        w.pause();remaining=w.cat.dash_ready_left;w.update(2)
        self.assertEqual(w.cat.dash_ready_left,remaining)
        w.pause();w.update(3)
        w.update(.4)
        self.assertLess(dash_dots(w)[0][4],dots[0][4])
        w.update(.2)
        self.assertFalse(dash_dots(w))
        w.dash({'right'})
        self.assertEqual(w.cat.dash_ready_left,0)
        self.assertTrue(dash_dots(w))

    def test_dots_follow_player_and_stay_inside_the_combat_view(self):
        w=arena('nabi',{'dash':2});w.dash({'right'})
        for x,y in ((300,80),(500,300),(1,0),(WORLD_WIDTH-1,640)):
            w.cat.x,w.cat.y=x,y
            for dx,dy,_,_,_ in dash_dots(w):
                self.assertTrue(6<=dx<=WORLD_WIDTH-6)
                self.assertTrue(63<=dy<=573)
        w.cat.hp=0
        self.assertFalse(dash_dots(w))


if __name__=='__main__':unittest.main()
