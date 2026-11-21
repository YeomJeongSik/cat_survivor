"""Actual SDL baby cooldown bar and buffered keyboard dashes through contact."""
import ctypes
import math
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.model import World,Enemy,WORLD_WIDTH

OUT=ROOT/'output/dash_feedback'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.enter_lobby();app.start()
                def arena(key,skills):
                    world=World(character_id=key,skills=skills);app.world=world
                    world.next_spawn_at=math.inf;world.items=[];world.spawn_food=lambda count:None
                    world.cat.x=550
                    return world
                baby=arena('baby',{'unlock':1})
                for ratio in (0,.25,.5,.9):
                    baby.howl_progress=baby.stats['interval']*ratio
                    app.draw();capture(OUT/f'baby_{ratio}.png')
                baby.howl_progress=baby.stats['interval']-.01
                app.update(.02);app.draw();capture(OUT/'baby_howl_reset.png')
                assert baby.howl_progress<.02
                baby.pause();progress=baby.howl_progress;app.update(1)
                assert baby.howl_progress==progress
                baby.pause();app.update(3)
                baby.cat.pierce_charges=1;baby.shoot(True)
                app.update(1);app.draw();capture(OUT/'baby_boost.png')
                assert abs(baby.howl_progress-progress-baby.stats['boost_speed'])<1e-8
                p.SDL_SetWindowSize(native.window,852,480);p.SDL_PumpEvents()
                app.draw();capture(OUT/'baby_small_window.png')
                p.SDL_SetWindowSize(native.window,WORLD_WIDTH,640);p.SDL_PumpEvents()
                world=arena('nabi',{'dash':1})
                enemy=Enemy(world.cat.x,world.cat.y+24,species='bee',state='TARGET_LOCK',spawn_grace=0)
                world.enemies=[enemy]
                def follow(enemy,dt):enemy.x,enemy.y=world.cat.x,world.cat.y+24
                world.update_enemy=follow
                def press_dash():
                    p.SDL_PumpEvents();p.SDL_FlushEvents(p.SDL_FIRSTEVENT,p.SDL_LASTEVENT)
                    event=p.SDL_Event();event.type=p.SDL_KEYDOWN;event.key.keysym.sym=p.SDLK_LSHIFT;event.key.repeat=0
                    p.SDL_PushEvent(ctypes.byref(event));app.events()
                    event.type=p.SDL_KEYUP;p.SDL_PushEvent(ctypes.byref(event));app.events()
                hp=world.cat.hp
                press_dash();app.update(.1);press_dash()
                assert len(world.cat.dash_queue)==1
                app.update(.1);app.draw();capture(OUT/'second_dash.png')
                assert world.cat.hp==hp and world.cat.dash_charges==0 and world.cat.dash_left>0
                app.update(.19);app.draw();capture(OUT/'dash_tail.png')
                assert world.cat.hp==hp and world.cat.dash_left==0 and world.cat.dash_guard>0
                app.update(.15);app.draw();capture(OUT/'guard_expired_contact.png')
                assert world.cat.hp==hp-1
                print('FEEDBACK SDL PASS: baby 0/25/50/90 percent bar, real howl reset, pause and special speed, minimum window; two native Shift presses buffer chained dashes; no contact damage through dash tail; damage resumes after finite guard')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
