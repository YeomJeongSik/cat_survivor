"""Wall-clock SDL measurement with an enemy continuously touching the player."""
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from protection_timing_smoke import contact_world
from game.ui import INK,SURFACE


def main():
    out=ROOT/'output/protection_timing/live_dash'
    p.open_canvas(1136,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,1136,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.show_play();w=contact_world('baby');app.world=w
                w.max_hp=w.cat.hp=3
                app.draw();p.update_canvas()
                w.dash({'right'})
                label='Dash immunity: 0.18s movement + 0.12s tail'
                app.draw();app.art.text(label,220,533,17,INK);p.update_canvas()
                start=previous=time.perf_counter()
                rows=[];first_hit=None;frame=0
                while time.perf_counter()-start<1.45:
                    now=time.perf_counter();dt=now-previous;previous=now
                    hp=w.cat.hp;app.update(dt)
                    wall=time.perf_counter()-start
                    row=dict(wall=wall,game=w.time,hp=w.cat.hp,dash_left=w.cat.dash_left,
                             dash_guard=w.cat.dash_guard,hurt_guard=w.cat.invincible,shield=w.shield_opacity)
                    rows.append(row)
                    app.draw()
                    p.draw_rectangle(200,510,936,556,*SURFACE,filled=True)
                    app.art.text(label,220,533,17,INK)
                    if w.cat.dash_guard>0:
                        p.draw_rectangle(220,514,220+600*w.cat.dash_guard/.3,520,70,145,180,filled=True)
                    if hp>w.cat.hp and first_hit is None:
                        first_hit=row;capture(out/'first_damage.png')
                    p.update_canvas();frame+=1
                    time.sleep(max(0,1/120-(time.perf_counter()-now)))
                assert first_hit is not None
                assert .3-1e-8<=w.hits[0]<=.3+1/120+1e-8
                assert all(r['hp']==3 for r in rows if r['dash_guard']>0)
                out.mkdir(parents=True,exist_ok=True)
                (out/'trace.json').write_text(json.dumps(dict(first_damage=first_hit,damage_times=w.hits,frames=rows),indent=2)+'\n')
                print('LIVE DASH PASS: first damage game=',round(w.hits[0],6),'wall=',round(first_hit['wall'],6),
                      'seconds; HP unchanged while dash protection > 0')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
