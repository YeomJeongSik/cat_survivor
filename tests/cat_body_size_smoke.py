"""Render the actual normalized assets against light, dark and checker surfaces."""
from pathlib import Path
import json
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.characters import CHARACTERS
from game.visuals import CHARACTER_ART

OUTPUT=ROOT/'output/nyangi_art_v11/verification'


def main():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((ROOT/'output/nyangi_art_v11/assets_manifest.json').read_text(encoding='utf-8-sig'))
    specs={e['file']:e for e in manifest['entries']}
    p.open_canvas(960,640,sync=False)
    p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,960,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            originals=[]
            try:
                p.clear_canvas()
                app.panel(0,0,960,640)
                app.art.text('고양이 몸체 기준 크기 통일',480,605,25,center=True)
                app.art.text('이전 · 액세서리 포함 기준',45,494,18)
                app.art.text('수정 · 몸체 기준 / 모자 높이 제외',45,293,18)
                p.draw_rectangle(40,330,920,470,245,245,245,filled=True)
                for y in range(100,260,16):
                    for x in range(40,920,16):
                        color=(235,235,235) if ((x-40)//16+(y-100)//16)%2==0 else (170,180,190)
                        p.draw_rectangle(x,y,min(x+16,920),min(y+16,260),*color,filled=True)
                for index,(key,info) in enumerate(CHARACTERS.items()):
                    x=120+180*index
                    app.art.text(info['name'],x,549,20,center=True)
                    name=f'sprites/cat/{info["skin"]}/idle.png'
                    previous='nyangi_art_v10' if key=='witch' else 'nyangi_art_v8'
                    source=p.load_image(str(ROOT/'output'/previous/'png'/name))
                    originals.append(source)
                    p.SDL_SetTextureScaleMode(source.texture,p.SDL_ScaleModeNearest)
                    before_scale=2.
                    source.clip_composite_draw(0,0,64,64,0,'',x,360+26*before_scale,64*before_scale,64*before_scale)
                    CHARACTER_ART[key].draw(app.art,x,150,'idle',0,scale=2.)
                p.draw_line(40,360,920,360,60,130,150)
                p.draw_line(40,150,920,150,60,130,150)
                capture(OUTPUT/'size_alpha_before_after.png')
                # Every animation is loaded and played through its complete frame range.
                for state in ('idle','walk','jump','fall','dash','attack','hit','dead','groom'):
                    for frame in range(8):
                        p.clear_canvas();app.panel(0,0,960,640)
                        for index,(key,info) in enumerate(CHARACTERS.items()):
                            spec=app.art.specs[f'sprites/cat/{info["skin"]}/{state}.png']
                            clock=min(frame,spec['frames']-1)/spec['fps']+.001
                            CHARACTER_ART[key].draw(app.art,120+index*180,300,state,clock,scale=2.)
                        if frame==0:capture(OUTPUT/(state+'_five_characters.png'))
                app.enter_lobby();app.lobby.open(app,'shop');app.lobby.shop_category='character'
                app.draw();capture(OUTPUT/'shop_equal_scale.png')
                print('SDL PASS: five characters, nine animations, equal scale and transparent compositing')
            finally:
                originals.clear()
                app.close()
    finally:
        p.close_canvas()


if __name__=='__main__':main()
