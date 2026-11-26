import ctypes
import hashlib
import json
import struct
import unittest
from unittest.mock import patch,Mock
from types import SimpleNamespace
import pico2d as p
from game.intro import Intro,ROOT,HAPPY_PORTRAITS_FOLDER,lobby_cat_point
from game.characters import CHARACTERS
import test_mouse_attacks


class PettingTests(unittest.TestCase):
    def test_petting_draws_each_entire_image_once_with_the_same_low_pivot(self):
        intro=Intro()
        for key,portrait in intro.lobby_portraits.items():
            intro.pet_character=key
            intro.pet_joy=1.;intro.pet_sway=1.;intro.pet_expression=.5
            width,height=portrait['size']
            art=Mock()
            art.image.return_value=SimpleNamespace(w=width,h=height,texture=object(),opacify=Mock())
            with patch('game.intro.native.renderer',None,create=True),patch('game.intro.p.SDL_SetTextureScaleMode'),patch('game.intro.p.get_canvas_height',return_value=640),patch('game.intro.p.SDL_RenderCopyExF') as draw,patch('game.intro.p.SDL_RenderCopyF') as split_draw:
                intro.draw_lobby_cat(art,1.375,key)
            self.assertEqual(draw.call_count,2)
            split_draw.assert_not_called()
            for call in draw.call_args_list:
                self.assertIsNone(call.args[2])
                destination,angle,pivot=call.args[3:6]
                self.assertAlmostEqual(angle,1.8)
                self.assertGreater(pivot.y,destination.h*.8)
                self.assertAlmostEqual(destination.x+pivot.x,483,places=4)
                self.assertAlmostEqual(destination.y+pivot.y,640-(112+.08*260),places=4)
            self.assertIs(draw.call_args_list[0].args[3],draw.call_args_list[1].args[3])

    def test_happy_assets_match_canvas_and_original_art_is_preserved(self):
        intro=Intro()
        self.assertEqual(set(intro.happy_portraits),set(CHARACTERS))
        metadata=json.loads((ROOT/f'assets/menu/{HAPPY_PORTRAITS_FOLDER}/manifest.json').read_text(encoding='utf-8'))
        for key,portrait in intro.lobby_portraits.items():
            original=(ROOT/'assets/menu'/portrait['image']).read_bytes()
            self.assertEqual(hashlib.sha256(original).hexdigest(),metadata['assets'][key]['original_sha256'])
            happy=(ROOT/'assets/menu'/intro.happy_portraits[key]).read_bytes()
            self.assertEqual(struct.unpack('>II',happy[16:24]),tuple(portrait['size']))
            self.assertNotEqual(original,happy)

    def test_separate_happy_image_crossfades_without_changing_original(self):
        intro=Intro()
        for key in CHARACTERS:
            normal=intro.lobby_portraits[key]['image']
            happy=f'{HAPPY_PORTRAITS_FOLDER}/{key}.png'
            intro.happy_portraits[key]=happy
            intro.pet_character=key
            intro.pet_expression=0
            self.assertEqual(intro.lobby_cat_layers(key),[(normal,1.)])
            for alpha in (.25,.5,1.):
                intro.pet_expression=alpha
                self.assertEqual(intro.lobby_cat_layers(key),[(normal,1.),(happy,alpha)])
            intro.update_petting(.1,key,False)
            self.assertEqual(intro.lobby_cat_layers(key),[(normal,1.)])

    def test_missing_happy_image_keeps_original_available(self):
        intro=Intro()
        intro.happy_portraits.clear()
        intro.pet_character='nabi';intro.pet_expression=1
        self.assertEqual(intro.lobby_cat_layers('nabi'),[(intro.lobby_portraits['nabi']['image'],1.)])

    def test_expression_eases_in_and_returns_to_normal(self):
        intro=Intro()
        intro.pet_press((460,320),0,'nabi')
        intro.pet_motion((490,320),0,'nabi')
        self.assertEqual(intro.pet_expression,0)
        intro.update_petting(.1,'nabi',True)
        self.assertGreater(intro.pet_expression,.1)
        self.assertLess(intro.pet_expression,1)
        intro.pet_last=None
        for _ in range(30):intro.update_petting(.1,'nabi',True)
        self.assertLess(intro.pet_expression,.01)
        intro.update_petting(.1,'nabi',False)
        self.assertEqual(intro.pet_expression,0)

    def test_all_cats_react_to_eight_directions_across_the_whole_image(self):
        for key in CHARACTERS:
            for dx,dy in ((20,0),(-20,0),(0,20),(0,-20),(20,20),(-20,20),(20,-20),(-20,-20)):
                intro=Intro()
                width,height=intro.lobby_portraits[key]['size']
                x,y=lobby_cat_point(0,intro.lobby_portraits[key],width*.5,height*.6)
                self.assertTrue(intro.pet_press((x,y),0,key))
                self.assertTrue(intro.pet_motion((x+dx,y+dy),0,key))
                self.assertGreater(intro.pet_joy,0)
            for px,py in ((.3,.25),(.5,.6),(.6,.88),(.8,.8)):
                intro=Intro()
                x,y=lobby_cat_point(0,intro.lobby_portraits[key],width*px,height*py)
                self.assertTrue(intro.pet_press((x,y),0,key))
                self.assertTrue(intro.pet_motion((x,y+5),0,key))

    def test_petting_requires_press_and_pauses_outside_until_reentry(self):
        for key in CHARACTERS:
            intro=Intro()
            left,bottom,right,top=intro.pet_box(0,key)
            x,y=(left+right)/2,(bottom+top)/2
            self.assertFalse(intro.pet_press((right+20,y),0,key))
            intro.pet_motion((x+20,y),0,key)
            self.assertEqual(intro.pet_joy,0)
            self.assertTrue(intro.pet_press((x,y),0,key))
            intro.pet_motion((x,y),0,key)
            self.assertEqual(intro.pet_joy,0)
            for dx in (20,-20,20,-20):intro.pet_motion((x+dx,y),0,key)
            self.assertGreater(intro.pet_joy,.5)
            self.assertTrue(intro.pet_hearts)
            self.assertLessEqual(len(intro.pet_hearts),4)
            intro.pet_motion((right+20,y),0,key)
            self.assertFalse(intro.pet_inside)
            joy=intro.pet_joy
            self.assertFalse(intro.pet_motion((x,y),0,key))
            self.assertEqual(intro.pet_joy,joy)
            self.assertTrue(intro.pet_motion((x,y+10),0,key))
            intro.update_petting(2,key,True)
            self.assertEqual(intro.pet_joy,0)
            self.assertFalse(intro.pet_hearts)

    def test_whole_image_hit_area_follows_the_rotated_canvas(self):
        intro=Intro()
        for key,portrait in intro.lobby_portraits.items():
            intro.pet_character=key;intro.pet_joy=1.
            width,height=portrait['size']
            for sway in (-1,1):
                intro.pet_sway=sway
                for px,py in ((1,1),(width-1,1),(1,height-1),(width-1,height-1)):
                    point=lobby_cat_point(1.375,portrait,px,py,1.,sway)
                    self.assertTrue(intro.pet_contains(point,1.375,key))
                point=lobby_cat_point(1.375,portrait,-10,height/2,1.,sway)
                self.assertFalse(intro.pet_contains(point,1.375,key))

    def test_panel_or_character_switch_clears_reaction(self):
        for enabled,key in ((False,'nabi'),(True,'black')):
            intro=Intro()
            intro.pet_press((460,320),0,'nabi')
            intro.pet_motion((480,320),0,'nabi')
            intro.update_petting(.01,key,enabled)
            self.assertIsNone(intro.pet_last)
            self.assertEqual(intro.pet_joy,0)


class PettingEventTests(unittest.TestCase):
    setUp=test_mouse_attacks.MouseAttackTests.setUp
    app=test_mouse_attacks.MouseAttackTests.app
    send=test_mouse_attacks.MouseAttackTests.send

    def test_ui_button_takes_priority_over_the_expanded_image_area(self):
        app=self.app('nabi');app.enter_lobby()
        app.buttons=[((450,230,520,280),'start',True)]
        app.click=Mock()
        self.send(app,p.SDL_MOUSEBUTTONDOWN,x=483+88,y=640-250)
        app.click.assert_called_once_with(483,250)
        self.assertIsNone(app.intro.pet_last)

    def test_purr_follows_vertical_body_strokes_and_stops_on_release(self):
        app=self.app('nabi');app.enter_lobby();app.audio.reset_mock()
        left,bottom,right,top=app.intro.pet_box(0,'nabi')
        x,y=round((left+right)/2)+88,640-round((bottom+top)/2)
        self.send(app,p.SDL_MOUSEMOTION,x=x,y=y)
        self.send(app,p.SDL_MOUSEBUTTONDOWN,x=x,y=y)
        self.send(app,p.SDL_MOUSEMOTION,x=x,y=y)
        app.audio.play.assert_not_called()
        self.send(app,p.SDL_MOUSEMOTION,x=x,y=y+20)
        app.audio.play.assert_called_once_with('pet')
        self.send(app,p.SDL_MOUSEBUTTONUP,x=x,y=y+20)
        app.update(.01)
        app.audio.stop_petting.assert_called()
        app.audio.reset_mock()
        app.lobby.open(app,'settings');app.audio.reset_mock()
        self.send(app,p.SDL_MOUSEBUTTONDOWN,x=x,y=y)
        self.send(app,p.SDL_MOUSEMOTION,x=x+20,y=y)
        app.audio.play.assert_not_called()

    def test_release_focus_loss_and_modal_block_petting(self):
        app=self.app('nabi');app.enter_lobby()
        left,bottom,right,top=app.intro.pet_box(0,'nabi')
        x,y=round((left+right)/2)+88,640-round((bottom+top)/2)
        self.send(app,p.SDL_MOUSEBUTTONDOWN,x=x,y=y)
        self.send(app,p.SDL_MOUSEMOTION,x=x+24,y=y)
        self.assertGreater(app.intro.pet_joy,0)
        self.send(app,p.SDL_MOUSEBUTTONUP,x=x+24,y=y)
        self.assertIsNone(app.intro.pet_last)
        app.intro.pet_joy=0
        self.send(app,p.SDL_MOUSEMOTION,x=x-24,y=y)
        self.assertEqual(app.intro.pet_joy,0)
        app.lobby.open(app,'settings')
        self.send(app,p.SDL_MOUSEBUTTONDOWN,x=x,y=y)
        self.send(app,p.SDL_MOUSEMOTION,x=x+24,y=y)
        self.assertEqual(app.intro.pet_joy,0)
        app.lobby.close(app)
        app.mouse_buttons.clear()
        self.send(app,p.SDL_MOUSEBUTTONDOWN,x=x,y=y)
        event=p.SDL_Event();event.type=p.SDL_WINDOWEVENT
        event.window.event=p.SDL_WINDOWEVENT_FOCUS_LOST
        pending=iter((event,None))
        def poll(pointer):
            value=next(pending)
            if value is None:return 0
            ctypes.memmove(pointer,ctypes.byref(value),ctypes.sizeof(value));return 1
        with patch('game.app.p.SDL_PollEvent',side_effect=poll):app.events()
        self.assertIsNone(app.intro.pet_last)
        self.assertFalse(app.mouse_buttons)
        event.type=p.SDL_RENDER_TARGETS_RESET
        pending=iter((event,None))
        with patch('game.app.p.SDL_PollEvent',side_effect=poll),patch('game.app.clear_surfaces') as clear:
            app.events()
        clear.assert_called_once()


if __name__=='__main__':unittest.main()
