"""Check cursor, reticle, projectile and UI coordinates through real SDL scaling."""
import ctypes as C
import math
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture,UI_WIDTH,CONTROLS_BUTTON
from game.model import WORLD_WIDTH

OUT=ROOT/'output/aim_alignment'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.SDL_SetHint(b'SDL_WINDOWS_DPI_SCALING',b'1')
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_SetWindowResizable(native.window,p.SDL_TRUE)
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.enter_lobby();app.start()
                w=app.world;w.next_spawn_at=math.inf;w.items=[];w.enemies=[];w.spawn_food=lambda count:None
                cases=0
                def send(kind,x,y):
                    event=p.SDL_Event();event.type=kind
                    data=event.motion if kind==p.SDL_MOUSEMOTION else event.button
                    data.windowID=p.SDL_GetWindowID(native.window);data.x=x;data.y=y
                    if kind!=p.SDL_MOUSEMOTION:data.button=p.SDL_BUTTON_LEFT
                    assert p.SDL_PushEvent(C.byref(event))==1
                    app.events()

                for width,height in ((1136,640),(852,480),(1280,720),(1000,800)):
                    p.SDL_SetWindowSize(native.window,width,height)
                    for _ in range(4):p.SDL_PumpEvents();app.draw();p.update_canvas()
                    p.SDL_FlushEvents(p.SDL_FIRSTEVENT,p.SDL_LASTEVENT)
                    for index,(fx,fy) in enumerate(((.25,.35),(.5,.5),(.75,.6))):
                        x,y=round(width*fx),round(height*fy)
                        lx,ly=C.c_float(),C.c_float()
                        p.SDL_RenderWindowToLogical(native.renderer,x,y,C.byref(lx),C.byref(ly))
                        expected=(lx.value,640-ly.value)
                        send(p.SDL_MOUSEMOTION,x,y)
                        for _ in range(4):
                            app.update(.01)
                            assert math.dist(w.aim,expected)<=1.5,(width,height,w.aim,expected)
                        self_mouse=(app.mouse[0]+(WORLD_WIDTH-UI_WIDTH)//2,app.mouse[1])
                        assert self_mouse==w.aim
                        w.cat.shot_cd=0;w.cat.ammo=1;w.cat.ammo_cd=0;w.projectiles=[]
                        send(p.SDL_MOUSEBUTTONDOWN,x,y)
                        shot=w.projectiles[-1]
                        dx,dy=expected[0]-w.cat.x,expected[1]-w.cat.y-26;length=math.hypot(dx,dy)
                        assert math.dist((shot.dx,shot.dy),(dx/length,dy/length))<.01
                        send(p.SDL_MOUSEBUTTONUP,x,y)
                        app.update(.01);assert math.dist(w.aim,expected)<=1.5
                        app.draw()
                        # Pink dot is the independently transformed cursor reference, for QA only.
                        p.draw_circle(*expected,3,255,80,190,filled=True)
                        capture(OUT/f'{width}x{height}_{index}.png');cases+=1
                    app.show_title();app.draw()
                    left,bottom,right,top=CONTROLS_BUTTON
                    ux=(left+right)/2+(WORLD_WIDTH-UI_WIDTH)//2;uy=640-(bottom+top)/2
                    px,py=C.c_int(),C.c_int()
                    p.SDL_RenderLogicalToWindow(native.renderer,ux,uy,C.byref(px),C.byref(py))
                    send(p.SDL_MOUSEBUTTONDOWN,px.value,py.value)
                    assert app.controls_popup,(width,height,app.mouse)
                    send(p.SDL_MOUSEBUTTONUP,px.value,py.value)
                    app.controls_popup=False;app.show_play()
                print(f'AIM SDL PASS: {cases} cursor/projectile positions; 4 window sizes including letterboxing; stationary-frame aim and UI clicks agree')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
