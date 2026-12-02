import unittest
from game.cooldown_ui import cooldown_bars,BAR_ALPHA,BAR_HEIGHT,BAR_WIDTH
from game.model import WORLD_WIDTH
from test_skills_combat import arena


class PlayerCooldownBarTests(unittest.TestCase):
    def test_only_cooling_attacks_show_in_fixed_skill_basic_order(self):
        w=arena('nabi',{'unlock':1})
        self.assertEqual(cooldown_bars(w),[])
        w.shoot();w.shoot(True)
        bars=cooldown_bars(w)
        self.assertEqual([bar[0] for bar in bars],['special','basic'])
        self.assertLess(bars[0][1],bars[1][1])
        self.assertEqual(bars[0][4],(255,214,61))
        self.assertEqual(bars[1][4],(174,178,184))
        self.assertAlmostEqual(BAR_ALPHA/255,.7,places=2)
        w.recover_attack_cooldowns(w.cat.ammo_cd+.01)
        self.assertEqual([b[0] for b in cooldown_bars(w)],['special'])
        w.recover_attack_cooldowns(w.cat.special_cd+.01)
        self.assertEqual(cooldown_bars(w),[])

    def test_progress_rises_from_empty_to_full_and_freezes_when_paused(self):
        w=arena('nabi',{'unlock':1});w.shoot();w.shoot(True)
        self.assertEqual([bar[3] for bar in cooldown_bars(w)],[0,0])
        w.recover_attack_cooldowns(w.stats['basic_cooldown']/2)
        self.assertAlmostEqual(cooldown_bars(w)[1][3],.5)
        before=cooldown_bars(w)
        w.pause();w.update(2)
        self.assertEqual(cooldown_bars(w),before)

    def test_automatic_attacks_locked_skills_and_available_reserve_stay_hidden(self):
        w=arena('witch');w.cat.ammo=0;w.cat.ammo_cd=.5
        self.assertEqual(cooldown_bars(w),[])
        w=arena('nabi',{'unlock':1});w.special_max=2
        w.cat.pierce_charges=1;w.cat.special_cd=5
        self.assertEqual(cooldown_bars(w),[])
        w.cat.hp=0;w.cat.pierce_charges=0
        self.assertEqual(cooldown_bars(w),[])

    def test_baby_basic_bar_follows_automatic_howl_cycle(self):
        w=arena('baby')
        interval=w.stats['interval']
        self.assertEqual([(bar[0],bar[3]) for bar in cooldown_bars(w)],[('basic',0)])
        w.update(interval/2)
        self.assertAlmostEqual(cooldown_bars(w)[0][3],.5)
        w.pause()
        w.update(1)
        self.assertAlmostEqual(cooldown_bars(w)[0][3],.5)
        w.pause()
        w.update(3)
        w.update(interval/2)
        self.assertAlmostEqual(cooldown_bars(w)[0][3],0)
        w.howl_progress=interval
        self.assertEqual(cooldown_bars(w),[])
        w.howl_progress=interval/2
        w.cat.hp=0
        self.assertEqual(cooldown_bars(w),[])

    def test_following_player_stays_inside_screen_edges_and_below_top_hud(self):
        w=arena('nabi',{'unlock':1});w.shoot();w.shoot(True)
        for x,y in ((300,80),(450,260),(WORLD_WIDTH-8,590),(8,0)):
            w.cat.x,w.cat.y=x,y
            for _,left,bottom,_,_ in cooldown_bars(w):
                self.assertGreaterEqual(left,0)
                self.assertLessEqual(left+BAR_WIDTH,WORLD_WIDTH)
                self.assertGreaterEqual(bottom,2)
                self.assertLessEqual(bottom+BAR_HEIGHT,578)
        w.cat.x,w.cat.y=300,150
        self.assertEqual(cooldown_bars(w)[0][1:3],(328,168))


if __name__=='__main__':unittest.main()
