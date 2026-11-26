import math
import ctypes
import tempfile
import unittest
from unittest.mock import patch

import pico2d as p
from game.model import ROOT,World,WORLD_WIDTH
from game.storage import Store
from test_rewards import headless_app


class MouseAttackTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'tests')
        self.addCleanup(self.temp.cleanup)
        self.store=Store(self.temp.name)

    def app(self,key):
        world=World(character_id=key,skills={'unlock':1})
        world.next_spawn_at=math.inf;world.items=[];world.spawn_food=lambda count:None
        return headless_app(self.store,world)

    def send(self,app,kind,button=p.SDL_BUTTON_LEFT,x=800,y=300):
        event=p.SDL_Event();event.type=kind
        data=event.motion if kind==p.SDL_MOUSEMOTION else event.button
        data.x=x;data.y=y
        if kind!=p.SDL_MOUSEMOTION:event.button.button=button
        pending=iter((event,None))
        def poll(pointer):
            value=next(pending)
            if value is None:return 0
            ctypes.memmove(pointer,ctypes.byref(value),ctypes.sizeof(value))
            return 1
        with patch('game.app.p.SDL_PollEvent',side_effect=poll),patch('game.app.p.get_canvas_width',return_value=WORLD_WIDTH):
            app.events()

    def test_cursor_and_aim_do_not_shift_after_the_click_frame(self):
        app=self.app('nabi')
        self.send(app,p.SDL_MOUSEBUTTONDOWN)
        self.assertEqual(app.mouse,(712,340))
        self.assertEqual(app.world.aim,(800,340))
        for _ in range(4):
            app.update(.01)
            self.assertEqual(app.world.aim,(800,340))

    def test_ninja_delayed_shot_uses_world_cursor_after_mouse_motion(self):
        app=self.app('ninja')
        self.send(app,p.SDL_MOUSEBUTTONDOWN)
        self.send(app,p.SDL_MOUSEMOTION,x=260,y=100)
        app.update(.21)
        self.assertEqual(app.world.aim,(260,540))
        expected=(260-app.world.cat.x,540-app.world.cat.y-26)
        length=math.hypot(*expected)
        shot=app.world.projectiles[-1]
        self.assertAlmostEqual(shot.dx,expected[0]/length)
        self.assertAlmostEqual(shot.dy,expected[1]/length)

    def test_left_press_fires_once_until_release_for_all_manual_characters(self):
        for key in ('nabi','black','ninja'):
            with self.subTest(character=key):
                app=self.app(key)
                self.send(app,p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_LEFT)
                self.assertEqual(app.world.cat.ammo,0)
                app.world.update(1.2,{'shoot'})
                self.send(app,p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_LEFT)
                self.assertEqual(app.world.cat.ammo,1)
                if key=='ninja':self.assertEqual(app.world.volley_left,0)
                self.send(app,p.SDL_MOUSEBUTTONUP,p.SDL_BUTTON_LEFT)
                self.send(app,p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_LEFT)
                self.assertEqual(app.world.cat.ammo,0)

    def test_right_press_is_not_retried_when_a_special_finishes(self):
        for key in ('nabi','black','ninja','witch','baby'):
            with self.subTest(character=key):
                app=self.app(key)
                self.send(app,p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_RIGHT)
                self.assertEqual(app.world.cat.pierce_charges,0)
                app.world.update(app.world.stats['special_cooldown']+.01)
                self.send(app,p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_RIGHT)
                self.assertEqual(app.world.cat.pierce_charges,1)
                self.send(app,p.SDL_MOUSEBUTTONUP,p.SDL_BUTTON_RIGHT)
                self.send(app,p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_RIGHT)
                self.assertEqual(app.world.cat.pierce_charges,0)

    def test_buttons_are_independent_and_an_empty_press_is_not_queued(self):
        app=self.app('nabi');app.world.cat.ammo=0
        app.world.cat.ammo_cd=app.world.stats['basic_cooldown']
        self.send(app,p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_LEFT)
        app.world.collect_churu();app.world.update(app.world.stats['basic_cooldown']+.01)
        self.send(app,p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_LEFT)
        self.assertEqual(app.world.cat.ammo,1)
        self.send(app,p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_RIGHT)
        self.assertEqual(app.world.cat.pierce_charges,0)
        self.send(app,p.SDL_MOUSEBUTTONUP,p.SDL_BUTTON_RIGHT)
        self.send(app,p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_LEFT)
        self.assertEqual(app.world.cat.ammo,1)
        self.send(app,p.SDL_MOUSEBUTTONUP,p.SDL_BUTTON_LEFT)
        self.send(app,p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_LEFT)
        self.assertEqual(app.world.cat.ammo,0)

    def test_ninja_burst_finishes_after_mouse_release(self):
        app=self.app('ninja')
        self.send(app,p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_LEFT)
        self.send(app,p.SDL_MOUSEBUTTONUP,p.SDL_BUTTON_LEFT)
        app.world.update(.41)
        self.assertEqual((app.world.cat.ammo,app.world.volley_left,len(app.world.projectiles)),(0,0,3))


if __name__=='__main__':unittest.main()
