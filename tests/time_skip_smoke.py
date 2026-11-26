"""Render the opening hint and exercise the actual SDL T binding with disposable saves."""
import ctypes
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App, capture, native, p
from game.audio import CHANNELS
from game.model import WORLD_WIDTH


def main():
    output=ROOT/'output/time_skip'
    p.open_canvas(WORLD_WIDTH,640,sync=False)
    p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.events()
                app.start()
                app.draw();capture(output/'locked.png')
                app.world.time=90.01
                app.store.unlock_time_skip(app.world)
                app.store.profile['gold']=100
                app.store.save_profile()
                app.start()
                for width,height in ((1136,640),(852,480),(1280,720)):
                    p.SDL_SetWindowSize(native.window,width,height)
                    p.SDL_PumpEvents()
                    app.draw();p.update_canvas()
                    app.draw();capture(output/f'hint_{width}.png')
                p.SDL_SetWindowSize(native.window,1136,640)
                app.draw();p.update_canvas()
                app.events()
                event=p.SDL_Event()
                event.type=p.SDL_KEYDOWN
                event.key.keysym.sym=p.SDLK_t
                event.key.repeat=0
                p.SDL_PushEvent(ctypes.byref(event))
                app.events()
                assert app.world.time_skip_elapsed==0
                assert app.store.profile['gold']==50
                for frame in range(112):
                    app.update(1/60)
                    if frame==0 and app.audio.available:
                        assert p.Mix_Playing(CHANNELS['clock_tick'])
                    if frame==20:
                        app.draw();capture(output/'fast_forward.png')
                    if frame<108:
                        assert not app.world.enemies
                    app.draw();p.update_canvas();p.delay(1/60)
                assert app.world.time>=90
                assert not app.world.enemies
                app.draw();capture(output/'arrived.png')
                app.start()
                app.update(2.01)
                assert not app.world.time_skip_offered
                app.draw();capture(output/'hint_expired.png')
                app.store.profile['gold']=49
                app.start()
                app.draw();capture(output/'insufficient_gold.png')
                print(f'SDL PASS: T key, 50 GOLD, no spawns, 90s arrival, 2s hint, 3 sizes, audio available={app.audio.available}')
            finally:
                app.close()
    finally:
        p.close_canvas()


if __name__=='__main__':main()
