"""Real SDL verification for impacts and cooldown completion, with isolated saves."""
import math
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pico2d as p
import pico2d.pico2d as native
from game.app import App
from game.audio import CHANNELS
from game.framework import capture
from game.model import World,Enemy,ROOT,WORLD_WIDTH
from game.cooldown_ui import cooldown_bars

OUT=ROOT/'output/player_cooldown_bars_v1'


def arena(key):
    w=World(character_id=key,skills={'unlock':1})
    w.next_spawn_at=math.inf;w.items=[];w.spawn_food=lambda count:None
    w.update_enemy=lambda enemy,dt:None
    return w


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                assert app.audio.available
                app.show_play();w=arena('nabi');app.world=w
                enemy=Enemy(w.cat.x,w.cat.y+24,species='bee',spawn_grace=0)
                w.enemies=[enemy]
                w.hit_enemy(enemy,.1,critical=False);app.update(0)
                assert p.Mix_Playing(CHANNELS['enemy_hit'])
                app.update(.001)
                assert w.cat.hp==w.max_hp-1 and p.Mix_Playing(CHANNELS['hurt'])
                assert app.audio.cursors['enemy_hit']==1 and app.audio.cursors['hurt']==1
                app.draw();capture(OUT/'player_hit.png')
                for width,height in ((1136,640),(852,480)):
                    p.SDL_SetWindowSize(native.window,width,height)
                    for _ in range(3):app.events();app.draw();p.update_canvas()
                    for key in ('nabi','black','ninja','witch','baby'):
                        w=arena(key);app.world=w
                        app.draw();capture(OUT/f'{key}_initial_{width}.png')
                        idle_bars=['basic'] if key=='baby' else []
                        assert [b[0] for b in cooldown_bars(w)]==idle_bars
                        for progress in (.05,.5,.95):
                            w.cat.ammo=0;w.cat.ammo_cd=w.stats['basic_cooldown']*(1-progress)
                            w.cat.pierce_charges=0;w.cat.special_cd=w.stats['special_cooldown']*(1-progress)
                            if key=='baby':w.howl_progress=w.stats['interval']*progress
                            expected=['special'] if key=='witch' else ['special','basic']
                            assert [b[0] for b in cooldown_bars(w)]==expected
                            app.draw();capture(OUT/f'{key}_fill_{int(progress*100)}_{width}.png')
                        app.update(max(w.cat.ammo_cd,w.cat.special_cd)+.01)
                        assert [b[0] for b in cooldown_bars(w)]==idle_bars
                        app.draw();capture(OUT/f'{key}_settled_{width}.png')
                print('PASS: player/monster hits; five cats at two sizes; vertical 5/50/95% fill; baby howl uses the common basic bar')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
