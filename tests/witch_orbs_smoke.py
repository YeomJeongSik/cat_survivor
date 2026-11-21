"""Native right-click doubles the witch's rendered orbs until expiry."""
import ctypes
import math
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.model import World,WORLD_WIDTH

OUT=ROOT/'output/witch_orbs'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.enter_lobby();app.start()
                for rank in range(4):
                    w=World(character_id='witch',skills={'unlock':1,'orbs':rank})
                    app.world=w;w.next_spawn_at=math.inf;w.items=[];w.spawn_food=lambda count:None
                    w.cat.x=550;w.cat.pierce_charges=1
                    app.update(.01);app.draw();capture(OUT/f'rank_{rank}_ordinary.png')
                    assert len(w.orb_positions)==2+rank*2
                    p.SDL_PumpEvents();p.SDL_FlushEvents(p.SDL_FIRSTEVENT,p.SDL_LASTEVENT)
                    event=p.SDL_Event();event.type=p.SDL_MOUSEBUTTONDOWN
                    event.button.windowID=p.SDL_GetWindowID(native.window)
                    event.button.button=p.SDL_BUTTON_RIGHT;event.button.x=720;event.button.y=320
                    p.SDL_PushEvent(ctypes.byref(event));app.events()
                    event.type=p.SDL_MOUSEBUTTONUP;p.SDL_PushEvent(ctypes.byref(event));app.events()
                    app.update(.01);app.draw();capture(OUT/f'rank_{rank}_special_start.png')
                    assert len(w.orb_positions)==(2+rank*2)*2
                    app.update(1);app.draw();capture(OUT/f'rank_{rank}_special_expanded.png')
                    app.update(w.stats['duration']);app.draw();capture(OUT/f'rank_{rank}_restored.png')
                    assert w.buff_start is None and len(w.orb_positions)==2+rank*2
                p.SDL_SetWindowSize(native.window,852,480);p.SDL_PumpEvents()
                app.draw();capture(OUT/'small_window.png')
                print('WITCH SDL PASS: ordinary 2/4/6/8; native right-click 4/8/12/16; expanding radius and restoration render; minimum window')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
