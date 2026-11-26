"""Render the full UI family with disposable saves for visual comparison."""
import sys
import tempfile
import time
import statistics
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.model import WORLD_WIDTH,DEATH_SECONDS
from game.lobby import MENU
from game.gacha import GachaReveal
from game import ui


def main():
    output=ROOT/'output/painted_ui_v1'/(sys.argv[1] if len(sys.argv)>1 else 'after')
    p.open_canvas(WORLD_WIDTH,640,sync=False)
    p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.ui_clock=0
                def shot(name):
                    app.draw();capture(output/(name+'.png'))
                shot('title')
                app.enter_lobby()
                shot('lobby')
                for name in (*MENU,'settings','sound','controls'):
                    app.lobby.open(app,name);shot(name);app.lobby.close(app)
                    app.lobby.panel=None
                app.store.profile['gold']=100000
                app.store.save_profile()
                result=app.store.transact('gacha',{'count':10},'painted-ui-preview')
                app.lobby.open(app,'shop')
                app.lobby.reveal=GachaReveal(result)
                app.lobby.reveal.clock=1
                shot('gacha')
                app.lobby.close(app);app.lobby.panel=None
                app.lobby.open(app,'equipment');shot('equipment_filled');app.lobby.close(app)
                app.lobby.ask(app,'buy_exp_potion',{'character_id':'nabi','count':1},['경험치 물약을 구매할까요?'])
                shot('confirmation')
                app.lobby.confirm=None
                app.start();app.world.cat.invincible=999;app.world.update(3)
                shot('play')
                app.world.pause();shot('pause')
                app.exit_confirm=True;shot('abandon');app.exit_confirm=False
                app.world.pause();app.world.update(3);app.world.begin_death();app.update(DEATH_SECONDS+.01)
                shot('result')
                app.enter_lobby()
                p.SDL_SetWindowSize(native.window,852,480)
                for _ in range(3):p.SDL_PumpEvents();app.draw();p.update_canvas()
                for name in (None,'skills','shop','equipment','sound'):
                    if name:app.lobby.open(app,name)
                    shot((name or 'lobby')+'_852')
                    app.lobby.panel=None
                if hasattr(ui,'_SURFACES'):
                    app.draw()
                    keys=tuple(ui._SURFACES)
                    timings=[]
                    for _ in range(45):
                        start=time.perf_counter();app.draw();p.update_canvas()
                        timings.append((time.perf_counter()-start)*1000)
                    assert set(keys)==set(ui._SURFACES)
                    assert len(ui._SURFACES)<=128
                    assert not p.SDL_GetRenderTarget(native.renderer)
                    print(f'UI CACHE PASS: {len(keys)} surfaces reused; median frame {statistics.median(timings):.1f} ms')
                print('PAINTED UI SDL PASS: all lobby panels, gacha, confirmation, HUD, pause, result, minimum viewport')
            finally:
                app.close()
                if hasattr(ui,'_SURFACES'):assert not ui._SURFACES
    finally:p.close_canvas()


if __name__=='__main__':main()
