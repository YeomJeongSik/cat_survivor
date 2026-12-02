"""Real SDL verification of saved-draw sounds and black-cat attack sectors."""
import ctypes
import math
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.audio import CHANNELS,GACHA_SOUNDS
from game.model import World,Enemy,WORLD_WIDTH

OUT=ROOT/'output/gacha_claw_feedback'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                assert app.audio.available,'Actual audio playback could not be verified'
                played=[];original_play=app.audio.play
                def play(name):played.append(name);original_play(name)
                app.audio.play=play
                app.enter_lobby();app.store.profile['gold']=5000
                app.lobby.open(app,'shop');app.lobby.ask(app,'gacha',{'count':10},['장비 뽑기'])
                app.lobby.operate(app)
                assert played==['gacha_open'] and p.Mix_Playing(CHANNELS['gacha_open'])
                app.update(.5);app.draw();capture(OUT/'opening.png')
                reveal=app.lobby.reveal
                for index,deadline in enumerate(reveal.reveal_times):
                    app.update(deadline-reveal.clock+.001)
                    if index==0:
                        assert p.Mix_Playing(CHANNELS['gacha_reveal'])
                app.update(.2);app.draw();capture(OUT/'result.png')
                expected=['gacha_open']+['gacha_reveal']*9+[reveal.result_cue]
                assert played==expected
                for _ in range(5):app.draw();app.update(.1)
                assert played==expected,'Redraw repeated a reveal sound'
                for name in GACHA_SOUNDS:
                    app.audio.play(name)
                    chunk=p.Mix_GetChunk(CHANNELS[name])
                    assert ctypes.cast(chunk,ctypes.c_void_p).value==ctypes.cast(app.audio.sounds[name].wav,ctypes.c_void_p).value
                print('GACHA SDL PASS: committed draw, nine slot chimes and one result chord, six WAV cues')
                app.lobby.close(app);app.lobby.close(app);app.show_play()
                for special in (False,True):
                    w=World(character_id='black',skills={'unlock':1});app.world=w
                    w.cat.x=520;w.cat.y=300;w.next_spawn_at=math.inf;w.spawn_food=lambda count:None;w.items=[]
                    w.update_enemy=lambda enemy,dt:None
                    w.aim=(1000,326);app.world_mouse=w.aim
                    w.enemies=[Enemy(x,326,species='bee',max_hp=4) for x in (610,675,735)]
                    app.draw();capture(OUT/('special_before.png' if special else 'basic_preview.png'))
                    w.cat.pierce_charges=1;w.shoot(special);app.update(.04)
                    self_hp=[enemy.hp for enemy in w.enemies]
                    assert self_hp[0]<w.enemies[0].max_hp
                    assert (self_hp[1]<w.enemies[1].max_hp)==special
                    assert self_hp[2]==w.enemies[2].max_hp
                    app.draw();capture(OUT/('special_range.png' if special else 'basic_range.png'))
                    blend=ctypes.c_int();p.SDL_GetRenderDrawBlendMode(native.renderer,ctypes.byref(blend))
                    assert blend.value==p.SDL_BLENDMODE_NONE
                p.SDL_SetWindowSize(native.window,852,480)
                for _ in range(3):p.SDL_PumpEvents();app.draw();p.update_canvas()
                app.draw();capture(OUT/'special_small.png')
                print('CLAW SDL PASS: basic/special sectors, actual inside/outside damage, blend state and minimum viewport')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
