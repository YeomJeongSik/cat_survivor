"""Verify hearts render over the actual world, without a bottom HUD background."""
import ctypes
import math
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pico2d as p
import pico2d.pico2d as native
from game.app import App
from game.framework import capture
from game.model import ROOT,World,WORLD_WIDTH

OUT=ROOT/'output/floating_hearts_bricks_v2'


def bottom_pixel():
    width,height=ctypes.c_int(),ctypes.c_int()
    p.SDL_GetRendererOutputSize(native.renderer,ctypes.byref(width),ctypes.byref(height))
    rgba=(ctypes.c_ubyte*4)()
    assert p.SDL_RenderReadPixels(native.renderer,p.SDL_Rect(width.value-20,height.value-20,1,1),p.SDL_PIXELFORMAT_RGBA32,rgba,4)==0
    return tuple(rgba)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.world=World();app.world.next_spawn_at=math.inf;app.show_play()
                for width,height in ((1136,640),(852,480)):
                    p.SDL_SetWindowSize(native.window,width,height)
                    for _ in range(3):app.events();app.draw();p.update_canvas()
                    for key in ('nabi','witch','baby'):
                        w=World(character_id=key);app.world=w;w.next_spawn_at=math.inf
                        for state,hp,hurt in (('full',w.max_hp,0),('hurt',w.max_hp-1,.5),('low',1,0)):
                            w.cat.hp=hp;w.cat.hurt_left=hurt
                            p.clear_canvas();app.background()
                            background=bottom_pixel()
                            app.gameplay()
                            expected=bottom_pixel()
                            assert expected!=background,'Ground bricks are missing below the floor'
                            app.draw()
                            assert bottom_pixel()==expected,'Bottom HUD still covers the world'
                            capture(OUT/f'{key}_{state}_{width}.png')
                print('PASS: full/hurt/low hearts over the world; no bottom panel; manual and automatic cats at two sizes')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
