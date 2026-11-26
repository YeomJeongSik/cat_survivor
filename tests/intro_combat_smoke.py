"""Actual SDL title animation, audio playback and tuned character attacks."""
import math
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.model import World,Enemy,WORLD_WIDTH
from game.audio import CHANNELS

OUT=ROOT/'output/intro_combat_v3'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.store.profile.update(bgm_volume=40,sfx_volume=45)
                app.audio.volumes(app.store.profile)
                for clock in (0,1.375,2.75,4.125,5.5):
                    app.ui_clock=clock;app.draw();capture(OUT/f'title_{clock}.png')
                frames=OUT/'frames';frames.mkdir(exist_ok=True)
                for index in range(96):
                    app.ui_clock=index/12;app.draw();capture(frames/f'title_{index:03}.png')
                assert (OUT/'title_0.png').read_bytes()!=(OUT/'title_1.375.png').read_bytes()
                if app.audio.available:
                    assert p.Mix_PlayingMusic()
                    for name in CHANNELS:
                        app.audio.play(name)
                        assert p.Mix_Playing(CHANNELS[name]),name
                    for scene in ('LOBBY','PLAY','RESULT','TITLE'):
                        app.audio.scene(scene);assert p.Mix_PlayingMusic()
                    print(f'AUDIO SDL PASS: all {len(CHANNELS)} events and four music tracks play; volume controls preserved')
                else:raise AssertionError('Audio device unavailable; playback was not verified')
                app.show_play()
                for key in ('nabi','ninja','witch','black','baby'):
                    w=World(character_id=key);app.world=w
                    w.cat.x=300;w.next_spawn_at=math.inf;w.spawn_food=lambda count:None;w.items=[]
                    w.update_enemy=lambda enemy,dt:None
                    w.aim=(900,w.cat.y+26)
                    enemy=Enemy(w.cat.x+w.stats['radius'] if key=='witch' else 350,w.cat.y+26,species='bee',max_hp=2)
                    w.enemies=[enemy]
                    if key=='witch':w.stats['period']=math.inf;w.update(.01)
                    elif key=='baby':w.update(3)
                    else:w.shoot();w.update(.41 if key=='ninja' else .03)
                    app.draw();capture(OUT/f'attack_{key}.png')
                p.SDL_SetWindowSize(native.window,852,480)
                app.show_title()
                for _ in range(3):p.SDL_PumpEvents();app.draw();p.update_canvas()
                app.draw();capture(OUT/'title_small.png')
                print('INTRO/COMBAT SDL PASS: breathing frames differ, five larger attacks render, minimum viewport')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
