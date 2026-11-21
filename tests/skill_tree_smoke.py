"""Actual node selection, spending and graph renders using a disposable save."""
import sys
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.skill_tree import positions,detail_layout
from game.skills import CATALOG,offer
from game.rewards import initial_character
from game.model import WORLD_WIDTH

OUT=ROOT/'output/skill_tree_graph'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.enter_lobby();app.lobby.open(app,'skills')
                # Measure every character/skill at both ends of its rank range with the actual font.
                for nodes in CATALOG.values():
                    definitions={n['id']:n for n in nodes}
                    for n in nodes:
                        for rank in (0,len(n['levels'])):
                            rows=detail_layout(app.art,n,rank,definitions)
                            for text,x,y,size,color in rows:
                                assert x+app.art.text_width(text,size)<=250,(n['id'],text)
                                assert 115<=y<=508,(n['id'],text,y)
                            for a,b in zip(rows,rows[1:]):
                                assert a[2]-b[2]>=(a[3]+b[3])/2,(n['id'],a,b)
                app.draw();capture(OUT/'locked.png')
                self_nodes=[action for _,action,_ in app.buttons if isinstance(action,tuple) and action[:2]==('lobby','skill')]
                assert len(self_nodes)==len(CATALOG['nabi'])
                app.click(*positions('nabi')['blood']);app.draw()
                assert app.lobby.skill_id=='blood' and app.lobby.panel=='skills'
                assert not next(enabled for _,action,enabled in app.buttons if action==('lobby','skill_upgrade'))
                app.store.profile['characters']['nabi'].update(level=21,skill_points=40)
                app.click(*positions('nabi')['hp']);app.draw();app.click(130,80)
                assert app.store.profile['characters']['nabi']['skills']=={'hp':1}
                app.draw();capture(OUT/'nabi_after_upgrade.png')
                app.lobby.close(app)
                for key in CATALOG:
                    app.store.profile['characters'][key]=initial_character()
                    c=app.store.profile['characters'][key];c.update(level=50,skill_points=100)
                    for _ in range(8):
                        from game.skills import upgrade
                        for n in CATALOG[key]:
                            if offer(key,c,n['id'])[0] is not None:upgrade(key,c,n['id'])
                    app.store.select_character(key);app.lobby.open(app,'skills')
                    app.lobby.skill_id='reset' if key=='ninja' else 'unlock'
                    app.draw();capture(OUT/(key+'_complete.png'))
                    app.lobby.close(app)
                p.SDL_SetWindowSize(native.window,852,480)
                app.lobby.open(app,'skills')
                for _ in range(4):
                    p.SDL_PumpEvents();app.draw();p.update_canvas()
                app.draw();capture(OUT/'small_window.png')
                print('SDL PASS: all five full graphs, locked selection, click-to-upgrade and small window')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
