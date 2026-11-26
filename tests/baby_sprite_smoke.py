"""Play the actual baby sheets through SDL using a disposable save."""
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.visuals import CHARACTER_ART
from game.ui import SURFACE,INK


def main():
    out=ROOT/'output/baby_integrated_v3'
    p.open_canvas(1136,760,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,1136,760)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                states=('idle','walk','jump','fall','dash','attack','hit','dead','groom')
                for tick in range(8):
                    p.clear_canvas();p.draw_rectangle(0,0,1136,760,*SURFACE,filled=True)
                    for column,(key,flip) in enumerate((('nabi',False),('baby',False),('baby',True))):
                        x=300+column*300
                        app.art.text(('나비','아기냥이','아기냥이 · 반대 방향')[column],x,725,22,INK,True)
                        for row,state in enumerate(states):
                            spec=app.art.specs[f'sprites/cat/{CHARACTER_ART[key].skin}/{state}.png']
                            clock=min(tick,spec['frames']-1)/spec['fps']+.001
                            CHARACTER_ART[key].draw(app.art,x,640-row*72,state,clock,scale=1.65,flip=flip)
                            if column==0:app.art.text(state,30,660-row*72,16,INK)
                    capture(out/f'gallery_{tick}.png')
                    p.update_canvas()
                app.close();p.close_canvas()
                p.open_canvas(640,480,sync=False);p.hide_lattice()
                p.SDL_RenderSetLogicalSize(native.renderer,640,480)
                app=App(folder)
                for tick in range(48):
                    p.clear_canvas();p.draw_rectangle(0,0,640,480,*SURFACE,filled=True)
                    for col,key in enumerate(('nabi','baby')):
                        x=240+col*250
                        app.art.text('나비' if col==0 else '아기냥이',x,450,22,INK,True)
                        for row,state in enumerate(('idle','walk','jump','groom')):
                            CHARACTER_ART[key].draw(app.art,x,330-row*90,state,tick/12,scale=2,flip=(tick>=24))
                            if col==0:app.art.text(state,20,355-row*90,16,INK)
                    capture(out/'frames'/f'{tick:03}.png');p.update_canvas()
                app.close();p.close_canvas()
                p.open_canvas(1136,640,sync=False);p.hide_lattice()
                p.SDL_RenderSetLogicalSize(native.renderer,1136,640)
                app=App(folder)
                app.store.profile['characters']['baby']=dict(app.store.profile['characters']['nabi'])
                app.store.profile['selected_character_id']='baby';app.start();app.world.update(3)
                app.world.cat.invincible=999;app.draw();capture(out/'in_game.png')
                app.enter_lobby();app.lobby.open(app,'character');app.draw();capture(out/'character_panel.png')
                print('BABY SDL PASS: all states/frames, both directions, actual game and character panel')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
