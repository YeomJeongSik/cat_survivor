"""Render dash stock, circular recovery and completion fade with real SDL."""
import math
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pico2d as p
import pico2d.pico2d as native
from game.app import App
from game.cooldown_ui import dash_dots
from game.framework import capture
from game.model import ROOT,World,WORLD_WIDTH

OUT=ROOT/'output/dash_dots_v1'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.world=World();app.world.next_spawn_at=math.inf
                app.show_play()
                for width,height in ((1136,640),(852,480)):
                    p.SDL_SetWindowSize(native.window,width,height)
                    for _ in range(3):
                        app.events();app.draw();p.update_canvas()
                    for key in ('nabi','black','ninja','witch','baby'):
                        w=World(character_id=key,skills={'dash':2,'unlock':1});app.world=w
                        w.next_spawn_at=math.inf;w.items=[]
                        assert not dash_dots(w)
                        for charges,progress in ((0,.1),(1,.5),(2,.9)):
                            w.cat.dash_charges=min(charges,w.dash_max-1)
                            w.cat.dash_cd=w.dash_cooldown*(1-progress)
                            app.draw();capture(OUT/f'{key}_{charges}_{width}.png')
                        w.cat.dash_charges=w.dash_max-1;w.cat.dash_cd=.01
                        w.update(.02)
                        assert dash_dots(w) and w.cat.dash_ready_left>0
                        app.draw();capture(OUT/f'{key}_flash_{width}.png')
                        w.update(.6);assert not dash_dots(w)
                        app.draw();capture(OUT/f'{key}_hidden_{width}.png')
                print('PASS: five cats at two sizes; charge dots, sequential arcs, full flash, fade and hide')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
