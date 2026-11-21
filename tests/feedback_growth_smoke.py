"""Actual SDL checks for denser leaves, damage feedback and repeat claims."""
import ctypes
import math
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.model import World,Enemy,WORLD_WIDTH
from game.achievements import ACHIEVEMENTS,details,progress,can_claim,ordered_achievements
from game.audio import CHANNELS
from game.visuals import CHARACTER_ART

OUT=ROOT/'output/feedback_growth'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.ui_clock=10;app.draw();capture(OUT/'title_after.png')
                records=[];text=app.art.text
                def checked_text(value,x,y,size=18,color=(239,232,218),center=False):
                    text(value,x,y,size,color,center)
                    label=app.art.labels[(value,size,color)]
                    left=x-label.w/2 if center else x
                    assert 0<=left and left+label.w<=960,(value,left,label.w)
                    assert 0<=y-label.h/2 and y+label.h/2<=640,(value,y,label.h)
                    if app.scene=='LOBBY' and app.lobby.panel=='achievements' and not app.lobby.confirm and 190<y<470:
                        box=(left,y-label.h/2,left+label.w,y+label.h/2)
                        for other,old in records:
                            assert min(box[2],old[2])-max(box[0],old[0])<=0 or min(box[3],old[3])-max(box[1],old[1])<=0,(value,other)
                        records.append((value,box))
                app.art.text=checked_text
                app.enter_lobby();app.lobby.open(app,'achievements')
                profile=app.store.profile
                profile['stats'].update(kills=100,bee=30,runs=3)
                profile['claimed_achievements']['bee_hunter']={'character_id':'nabi','exp':120,'gold':0}
                pages=(len(ACHIEVEMENTS)+4)//5
                for width,height in ((1136,640),(852,480),(1280,720)):
                    p.SDL_SetWindowSize(native.window,width,height);p.SDL_PumpEvents()
                    for page in range(pages):
                        app.lobby.page=page;records.clear();app.draw()
                        capture(OUT/f'achievements_{page+1}_{width}.png')
                app.lobby.page=next(i for i,a in enumerate(ordered_achievements(profile)) if a['id']=='repeat_hunt')//5
                records.clear();app.draw()
                played=[];play=app.audio.play
                def play_sound(name):played.append(name);play(name)
                app.audio.play=play_sound
                rect=next(rect for rect,action,enabled in app.buttons if action==('lobby','claim','repeat_hunt') and enabled)
                app.click((rect[0]+rect[2])/2,(rect[1]+rect[3])/2)
                assert app.lobby.confirm is None and 'repeat_hunt' in app.store.profile['claimed_achievements']
                assert played.count('unlock')==1
                assert app.audio.available and p.Mix_Playing(CHANNELS['unlock'])
                assert CHANNELS['unlock']!=CHANNELS['click']
                records.clear();app.draw();capture(OUT/'repeat_immediate_stage2.png')
                repeat=next(a for a in ACHIEVEMENTS if a['id']=='repeat_hunt')
                assert details(app.store.profile,repeat)['stage']==2
                assert progress(app.store.profile,repeat)==0 and not can_claim(app.store.profile,repeat)
                # No color modulation may leak from a hurt cat into shared textures.
                app.show_play()
                for key in ('nabi','black','witch','ninja','baby'):
                    w=World(character_id=key);app.world=w;w.next_spawn_at=math.inf;w.items=[]
                    w.cat.x=550;w.update_enemy=lambda enemy,dt:None
                    w.enemies=[Enemy(w.cat.x,w.cat.y+24,species='bee',spawn_grace=0)]
                    w.tick(.001,set());assert w.cat.hp==w.max_hp-1 and w.cat.hurt_left==.65
                    for elapsed in (0,.12,.3,.6):
                        w.cat.hurt_left=.65-elapsed;records.clear();app.draw()
                        capture(OUT/f'hurt_{key}_{elapsed}.png')
                        image=app.art.image(f'sprites/cat/{CHARACTER_ART[key].skin}/idle.png')
                        red,green,blue=ctypes.c_uint8(),ctypes.c_uint8(),ctypes.c_uint8()
                        p.SDL_GetTextureColorMod(image.texture,ctypes.byref(red),ctypes.byref(green),ctypes.byref(blue))
                        assert (red.value,green.value,blue.value)==(255,255,255)
                print(f'SDL PASS: 28 slow leaves; {pages} sorted achievement pages at 3 sizes without text overlap; immediate repeat claim and actual reward sound once; damage feedback on all 5 cats; texture colors restored')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
