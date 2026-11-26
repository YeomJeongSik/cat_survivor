"""Actual SDL input and rendering for independent, single-use attack cooldowns."""
import ctypes as C
import hashlib
import math
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.skills import CATALOG
from game.skill_tree import detail_layout
from test_skills_combat import arena,complete

OUT=ROOT/'output/current_verification'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    def saves():
        return {str(f):hashlib.sha256(f.read_bytes()).hexdigest()
                for f in (ROOT/'save').rglob('*') if f.is_file()}
    original=saves()
    p.open_canvas(1136,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,1136,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.enter_lobby();app.start()
                def mouse(kind,button):
                    x,y=C.c_int(),C.c_int()
                    p.SDL_RenderLogicalToWindow(native.renderer,900,300,C.byref(x),C.byref(y))
                    event=p.SDL_Event();event.type=kind
                    event.button.windowID=p.SDL_GetWindowID(native.window)
                    event.button.button=button;event.button.x=x.value;event.button.y=y.value
                    assert p.SDL_PushEvent(C.byref(event))==1
                    app.events()

                def advance(world,seconds):
                    for _ in range(math.ceil(seconds*60)):world.update(1/60)

                layouts=0
                for width,height in ((1136,640),(852,480)):
                    p.SDL_SetWindowSize(native.window,width,height)
                    for _ in range(3):p.SDL_PumpEvents();app.draw();p.update_canvas()
                    p.SDL_FlushEvents(p.SDL_FIRSTEVENT,p.SDL_LASTEVENT)
                    for key in CATALOG:
                        w=arena(key,{'unlock':1});app.world=w;app.mouse_buttons.clear()
                        mouse(p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_LEFT)
                        if key not in ('witch','baby'):assert w.cat.ammo==0
                        basic=w.cat.ammo_cd
                        mouse(p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_RIGHT)
                        assert w.cat.pierce_charges==0 and w.cat.ammo_cd==basic,(width,key,w.mode,w.cat.pierce_charges,w.cat.ammo_cd,basic,app.mouse_buttons)
                        advance(w,.2)
                        before=(w.cat.ammo_cd,w.cat.special_cd)
                        w.collect_churu()
                        assert (w.run_exp,w.run_gold)==(2,1)
                        assert (w.cat.ammo_cd,w.cat.special_cd)==before
                        app.draw()
                        if key=='nabi':capture(OUT/f'cooldown_waiting_{width}.png')
                        advance(w,w.stats['basic_cooldown'])
                        assert (w.cat.ammo,w.cat.pierce_charges)==(1,0)
                        advance(w,w.cat.special_cd+.01)
                        mouse(p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_LEFT)
                        mouse(p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_RIGHT)
                        assert (w.cat.ammo,w.cat.pierce_charges)==(1,1),key
                        app.draw()
                        if key=='nabi' and width==1136:capture(OUT/'cooldown_ready.png')
                        for button in (p.SDL_BUTTON_LEFT,p.SDL_BUTTON_RIGHT):mouse(p.SDL_MOUSEBUTTONUP,button)
                        mouse(p.SDL_MOUSEBUTTONDOWN,p.SDL_BUTTON_RIGHT)
                        assert w.cat.pierce_charges==0
                        mouse(p.SDL_MOUSEBUTTONUP,p.SDL_BUTTON_RIGHT)
                        # Measure every changed detail with actual SDL font metrics.
                        definitions={n['id']:n for n in CATALOG[key]}
                        for node in CATALOG[key]:
                            for rank in range(len(node['costs'])+1):
                                rows=detail_layout(app.art,node,rank,definitions)
                                for text,x,y,size,color in rows:
                                    assert app.art.text_width(text,size)<=225,(key,node['id'],text)
                                    assert 122<=y<=520,(key,node['id'],y)
                                layouts+=1
                    w=arena('nabi',{'unlock':1});app.world=w
                app.enter_lobby()
                app.store.profile['characters']['nabi']=complete('nabi')
                app.lobby.open(app,'skills');app.lobby.skill_id='ammo'
                app.draw();capture(OUT/'cooldown_skill_tree_small.png')
                print(f'COOLDOWN SDL PASS: five cats, two sizes, real press/hold/release, loot, {layouts} detail layouts')
            finally:app.close()
    finally:p.close_canvas()
    assert saves()==original,'User saves changed'
    print('USER SAVE HASHES UNCHANGED')


if __name__=='__main__':main()
