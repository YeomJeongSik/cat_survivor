"""Witch-only visual inspection of every cleaned frame on contrasting surfaces."""
import json
from pathlib import Path
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture

OUTPUT=ROOT/'output/nyangi_art_v10/verification'


def main():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((ROOT/'output/nyangi_art_v10/assets_manifest.json').read_text(encoding='utf-8-sig'))
    p.open_canvas(1152,864,sync=False)
    p.hide_lattice();p.SDL_RenderSetLogicalSize(native.renderer,1152,864)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            old=[]
            try:
                for index,e in enumerate(manifest['entries']):
                    old.append(p.load_image(str(ROOT/'output/nyangi_art_v9/png'/e['file'])))
                    p.SDL_SetTextureScaleMode(old[-1].texture,p.SDL_ScaleModeNearest)
                for background,color in [('light',(245,245,245)),('dark',(35,52,48)),('checker',(185,195,205))]:
                    p.clear_canvas();p.draw_rectangle(0,0,1152,864,*color,filled=True)
                    if background=='checker':
                        for y in range(0,864,16):
                            for x in range(0,1152,16):
                                if (x//16+y//16)%2==0:p.draw_rectangle(x,y,x+16,y+16,225,225,225,filled=True)
                    for row,e in enumerate(manifest['entries']):
                        y=804-row*90
                        app.art.text(Path(e['file']).stem,8,y+10,14,(90,150,120))
                        for frame in range(e['frames']):
                            x=155+frame*137
                            app.art.sprite(e['file'],x,y,(frame+.01)/e['fps'],scale=2.)
                    capture(OUTPUT/f'all_67_frames_{background}.png')
                p.clear_canvas();app.panel(0,0,1152,864)
                app.art.text('위치냥이 외곽선 수정 전 / 수정 후',576,825,24,center=True)
                for col,e in enumerate(manifest['entries'][:3]):
                    x=195+col*370
                    app.art.text(Path(e['file']).stem,x,765,20,center=True)
                    old[col].clip_composite_draw(0,0,64,64,0,'',x,560,256,256)
                    app.art.sprite(e['file'],x,270,0,scale=4.)
                app.art.text('수정 전',30,680,18)
                app.art.text('수정 후',30,390,18)
                capture(OUTPUT/'before_after.png')
                app.enter_lobby();app.store.profile['characters']['witch']=dict(level=1,exp=0,skill_points=0,skills={})
                app.store.select_character('witch');app.lobby.open(app,'shop');app.lobby.shop_category='character'
                app.draw();capture(OUTPUT/'witch_in_shop.png')
                print('SDL PASS: all 67 witch frames on light/dark/checker, comparison and live shop')
            finally:
                old.clear();app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
