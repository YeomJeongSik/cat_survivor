"""Real SDL verification of the title, lobby, inventory, and skill graph."""
import sys
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture,CONTROLS_BUTTON
from game.model import WORLD_WIDTH

OUT=ROOT/'output/interface_redesign'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.draw();capture(OUT/'title.png')
                rect=CONTROLS_BUTTON;app.click((rect[0]+rect[2])/2,(rect[1]+rect[3])/2)
                assert app.controls_popup
                app.controls_popup=False
                app.draw();app.click(202,216)
                assert app.scene=='LOBBY'
                app.store.profile['gold']=5000
                app.store.transact('gacha',{'count':10},'visual-inventory')
                app.draw();capture(OUT/'lobby.png')
                app.lobby.open(app,'equipment');app.draw();capture(OUT/'equipment.png')
                assert any(action==('lobby','gear','equip') and enabled for _,action,enabled in app.buttons)
                app.lobby.close(app)
                app.store.profile['characters']['nabi'].update(level=21,skill_points=40)
                app.lobby.open(app,'skills');app.draw();capture(OUT/'skills.png')
                app.lobby.close(app)
                for name in ('character','achievements','settings','sound','controls','shop'):
                    app.lobby.open(app,name);app.draw();capture(OUT/f'{name}.png')
                    assert app.lobby.panel==name
                    assert all(action!='start' for _,action,_ in app.buttons)
                    app.lobby.close(app)
                app.lobby.close(app);app.show_title()
                p.SDL_SetWindowSize(native.window,852,480)
                for _ in range(4):p.SDL_PumpEvents();app.draw();p.update_canvas()
                app.draw();capture(OUT/'title_small.png')
                print('SDL PASS: title controls/start, lobby, equipment, skills, character, achievements, settings, sound, controls, shop and minimum viewport')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
