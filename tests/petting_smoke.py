"""Render real SDL menu feedback and exercise native cursor restoration."""
import ctypes
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pico2d as p
import pico2d.pico2d as native
from game.app import App
from game.model import ROOT,WORLD_WIDTH
from game.framework import capture
from game.rewards import initial_character

OUT=ROOT/'output/menu_petting_full_area_v1'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    create_cursor=p.SDL_CreateColorCursor
    def record_cursor(surface,x,y):
        assert p.IMG_SavePNG(surface,str(OUT/'paw_cursor_v1.png').encode('utf-8'))==0
        return create_cursor(surface,x,y)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            with patch('game.menu_cursor.p.SDL_CreateColorCursor',side_effect=record_cursor):app=App(folder)
            try:
                app.draw();capture(OUT/'title.png')
                assert app.cursor.active
                app.enter_lobby()
                for key in app.intro.lobby_portraits:
                    app.store.profile['characters'].setdefault(key,initial_character())
                    app.store.profile['selected_character_id']=key
                    app.update(0);app.draw();capture(OUT/f'{key}_before.png')
                    assert key in app.intro.happy_portraits, f'Missing happy portrait: {key}'
                    left,bottom,right,top=app.intro.pet_box(0,key)
                    x,y=(left+right)/2,(bottom+top)/2
                    assert app.intro.pet_press((x,y),0,key)
                    for dx,dy in ((0,22),(0,-22),(22,22),(-22,-22)):app.intro.pet_motion((x+dx,y+dy),0,key)
                    app.update(.2)
                    assert app.intro.pet_expression>.8
                    app.draw();capture(OUT/f'{key}_petted.png')
                    expression=app.intro.pet_expression
                    app.intro.pet_expression=.5
                    app.draw();capture(OUT/f'{key}_half.png')
                    app.intro.pet_expression=expression
                    for sway,label in ((-1,'left'),(1,'right')):
                        app.intro.pet_joy=1.;app.intro.pet_sway=sway
                        app.draw();capture(OUT/f'{key}_lean_{label}.png')
                    app.intro.pet_last=None
                    app.update(2)
                    assert app.intro.pet_joy==0
                    app.update(.5)
                    assert app.intro.pet_expression<.01
                    app.draw();capture(OUT/f'{key}_released.png')
                app.lobby.open(app,'settings');app.update(.01);app.draw()
                assert app.cursor.active and not app.can_pet()
                app.lobby.close(app)
                app.start();app.draw()
                assert not app.cursor.active
                assert ctypes.cast(p.SDL_GetCursor(),ctypes.c_void_p).value==ctypes.cast(app.cursor.default,ctypes.c_void_p).value
                app.show_title();app.draw()
                assert app.cursor.active
                p.SDL_SetWindowSize(native.window,852,480)
                for _ in range(3):
                    app.events();app.draw();p.update_canvas()
                app.draw();capture(OUT/'title_small.png')
                app.enter_lobby()
                for _ in range(3):app.draw();p.update_canvas()
                app.draw();capture(OUT/'lobby_small.png')
                print(f'PASS: five cats, feedback decay, cursor restoration, 852x480; separate happy portraits={len(app.intro.happy_portraits)}/5')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
