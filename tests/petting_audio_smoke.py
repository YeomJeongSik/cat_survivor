"""Use real SDL mouse events, WAV loading, channels, volume, and fade-out."""
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pico2d as p
from game.app import App
from game.audio import CHANNELS
from game.model import ROOT,WORLD_WIDTH
from game.rewards import initial_character


def send(app,kind,x,y):
    event=p.SDL_Event();event.type=kind
    data=event.motion if kind==p.SDL_MOUSEMOTION else event.button
    data.x=round(x+88);data.y=640-round(y)
    if kind!=p.SDL_MOUSEMOTION:event.button.button=p.SDL_BUTTON_LEFT
    assert p.SDL_PushEvent(event)==1
    app.events()


def main():
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                assert app.audio.available,'Real audio device unavailable'
                app.enter_lobby();channel=CHANNELS['pet']
                for key in app.intro.lobby_portraits:
                    app.store.profile['characters'].setdefault(key,initial_character())
                    app.store.profile['selected_character_id']=key;app.update(0)
                    left,bottom,right,top=app.intro.pet_box(0,key)
                    x,y=(left+right)/2,(bottom+top)/2
                    send(app,p.SDL_MOUSEBUTTONDOWN,x,y)
                    assert not p.Mix_Playing(channel)
                    send(app,p.SDL_MOUSEMOTION,x,y+16)
                    assert p.Mix_Playing(channel)
                    index=app.audio.cursors['pet']
                    for dx,dy in ((-16,16),(16,-16),(0,16),(16,0)):send(app,p.SDL_MOUSEMOTION,x+dx,y+dy)
                    assert app.audio.cursors['pet']==index
                    send(app,p.SDL_MOUSEBUTTONUP,x+16,y);app.update(.01)
                    p.SDL_Delay(40)
                    assert p.Mix_FadingChannel(channel)==p.MIX_FADING_OUT
                    send(app,p.SDL_MOUSEBUTTONDOWN,x,y)
                    send(app,p.SDL_MOUSEMOTION,x,y+16)
                    assert p.Mix_Playing(channel)
                    assert p.Mix_FadingChannel(channel)==p.MIX_NO_FADING
                    assert app.audio.cursors['pet']==index+1
                    assert p.Mix_Volume(channel,-1)==app.audio.pet_volume
                    send(app,p.SDL_MOUSEBUTTONUP,x,y+16);app.update(.01)
                    p.SDL_Delay(200)
                    assert not p.Mix_Playing(channel)
                for level in (1,35,70):
                    app.store.profile['sfx_volume']=level;app.audio.volumes(app.store.profile)
                    for _ in range(3):
                        send(app,p.SDL_MOUSEBUTTONDOWN,x,y)
                        send(app,p.SDL_MOUSEMOTION,x,y+16)
                        assert p.Mix_Playing(channel)
                        assert p.Mix_Volume(channel,-1)==app.audio.pet_volume>0
                        send(app,p.SDL_MOUSEBUTTONUP,x,y+16)
                        for frame in range(25):app.update(.008);p.SDL_Delay(8)
                        assert not p.Mix_Playing(channel)
                app.store.profile['sfx_volume']=0;app.audio.volumes(app.store.profile)
                assert p.Mix_Volume(channel,-1)==0
                app.audio.play('pet');assert not p.Mix_Playing(channel)
                app.store.profile['sfx_volume']=50;app.audio.volumes(app.store.profile)
                app.audio.play('pet');assert p.Mix_Playing(channel)
                app.start();p.SDL_Delay(220)
                assert not p.Mix_Playing(channel)
                print('PASS: five cats, rapid re-petting during fade, three repeated strokes at 1/35/70% SFX, no stacking, mute, scene exit')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
