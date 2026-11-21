"""Native SDL drag/release, fixed bar geometry and atomic bulk purchase."""
import copy
import ctypes as C
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture,INK,UI_WIDTH
from game.model import WORLD_WIDTH
from game.lobby import POTION_BAR,POTION_BOUNDS

OUT=ROOT/'output/potion_quantity'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.enter_lobby();app.lobby.open(app,'shop');app.lobby.shop_category='growth'
                records=[];checking=False;text=app.art.text;modal=app.modal
                def checked_modal(*bounds):
                    nonlocal checking
                    modal(*bounds)
                    if bounds==POTION_BOUNDS:checking=True
                def checked_text(value,x,y,size=18,color=INK,center=False):
                    text(value,x,y,size,color,center)
                    if not checking:return
                    label=app.art.labels[(value,size,color)]
                    left=x-label.w/2 if center else x
                    box=(left,y-label.h/2,left+label.w,y+label.h/2)
                    assert POTION_BOUNDS[0]<=box[0]<box[2]<=POTION_BOUNDS[2],(value,box)
                    assert POTION_BOUNDS[1]<=box[1]<box[3]<=POTION_BOUNDS[3],(value,box)
                    for other,old in records:
                        assert min(box[2],old[2])<=max(box[0],old[0]) or min(box[3],old[3])<=max(box[1],old[1]),(value,other)
                    records.append((value,box))
                app.art.text=checked_text;app.modal=checked_modal
                def draw(name=None):
                    nonlocal checking
                    checking=False;records.clear();app.draw()
                    if name:capture(OUT/(name+'.png'))
                def send(kind,x,y):
                    px,py=C.c_int(),C.c_int()
                    p.SDL_RenderLogicalToWindow(native.renderer,x+(WORLD_WIDTH-UI_WIDTH)//2,640-y,C.byref(px),C.byref(py))
                    event=p.SDL_Event();event.type=kind
                    data=event.motion if kind==p.SDL_MOUSEMOTION else event.button
                    data.windowID=p.SDL_GetWindowID(native.window);data.x=px.value;data.y=py.value
                    if kind!=p.SDL_MOUSEMOTION:data.button=p.SDL_BUTTON_LEFT
                    assert p.SDL_PushEvent(C.byref(event))==1
                    app.events()
                left,y,right=POTION_BAR
                assert right-left==400
                for width,height in ((1136,640),(852,480),(1280,720)):
                    p.SDL_SetWindowSize(native.window,width,height)
                    for _ in range(3):p.SDL_PumpEvents();draw();p.update_canvas()
                    p.SDL_FlushEvents(p.SDL_FIRSTEVENT,p.SDL_LASTEVENT)
                    for gold in (74,75,300,7500,75000000):
                        app.store.profile['gold']=gold;before=copy.deepcopy(app.store.profile)
                        app.lobby.action(app,('buy_exp_potion',));draw()
                        maximum=gold//75
                        assert app.lobby.potion_order['count']==0
                        assert not next(enabled for rect,action,enabled in app.buttons if action==('lobby','potion_buy'))
                        if maximum:
                            with patch.object(app,'save',wraps=app.save) as save:
                                send(p.SDL_MOUSEBUTTONDOWN,left,y)
                                send(p.SDL_MOUSEMOTION,right,y)
                                assert app.lobby.potion_order['count']==maximum
                                send(p.SDL_MOUSEBUTTONUP,right,y)
                                assert app.dragging is None
                                send(p.SDL_MOUSEMOTION,left,y)
                                assert app.lobby.potion_order['count']==maximum
                                save.assert_not_called()
                            app.lobby.action(app,('potion_step',-1))
                            assert app.lobby.potion_order['count']==maximum-1
                            app.lobby.action(app,('potion_step',1))
                        draw(f'quantity_{maximum}_{width}')
                        app.lobby.action(app,('potion_cancel',))
                        assert app.store.profile==before and app.dragging is None
                app.store.profile['gold']=225
                app.lobby.action(app,('buy_exp_potion',));draw()
                send(p.SDL_MOUSEBUTTONDOWN,left,y);send(p.SDL_MOUSEMOTION,right,y);send(p.SDL_MOUSEBUTTONUP,right,y)
                assert app.lobby.potion_order['count']==3
                draw('three_selected')
                app.click(600,178)
                assert app.lobby.potion_order is None and app.lobby.confirm is None
                assert app.store.profile['gold']==0
                cat=app.store.profile['characters']['nabi']
                assert (cat['level'],cat['exp'],cat['skill_points'])==(2,50,2)
                draw('three_purchased')
                print('QUANTITY SDL PASS: fixed 400px bar; MAX 0/1/4/100/1,000,000; three window sizes; real drag/release; integer fine adjustment; cancel without save; 3 potions = 225 GOLD / 150 EXP once; no text overlap')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
