"""Verify the new lobby portrait in SDL without touching the user's saves."""
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.model import WORLD_WIDTH


def main():
    output=ROOT/'output/lobby_cats_brush_v1'
    p.open_canvas(WORLD_WIDTH,640,sync=False)
    p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.enter_lobby()
                app.ui_clock=0
                with patch.object(app.intro,'draw_lobby_cat',side_effect=lambda art,clock,character: app.cat(483,132,'idle',clock,scale=3.5)):
                    app.draw()
                    capture(output/'before.png')
                for width,height in ((1136,640),(852,480),(1280,720)):
                    p.SDL_SetWindowSize(native.window,width,height)
                    for _ in range(3):
                        p.SDL_PumpEvents();app.draw();p.update_canvas()
                    for clock in (0,1.375,4.125):
                        app.ui_clock=clock
                        app.draw()
                        capture(output/f'nabi_{width}_{clock}.png')
                for selected in ('nabi','black','witch','ninja','baby'):
                    app.store.profile['characters'].setdefault(selected,dict(app.store.profile['characters']['nabi']))
                    app.store.profile['selected_character_id']=selected
                    with patch.object(app.intro,'draw_lobby_cat',wraps=app.intro.draw_lobby_cat) as portrait:
                        app.draw()
                        portrait.assert_called_once_with(app.art,app.ui_clock,selected)
                        capture(output/f'{selected}_selected.png')
                print('LOBBY PORTRAIT SDL PASS: three sizes, breathing phases, all equipped characters mapped')
            finally:
                app.close()
    finally:
        p.close_canvas()


if __name__=='__main__':main()
