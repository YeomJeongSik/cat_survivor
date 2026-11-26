"""Check real SDL hit rendering for all five cats using temporary saves."""
import ctypes
import math
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.model import World,Enemy,WORLD_WIDTH
from game.visuals import CHARACTER_ART


def main():
    out=ROOT/'output/hit_animation'
    out.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False)
    p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.show_play()
                draw_cat=app.cat
                poses=[]
                def record(*args,**kwargs):
                    poses.append((args[2],args[3]))
                    return draw_cat(*args,**kwargs)
                app.cat=record
                for key in CHARACTER_ART:
                    w=World(character_id=key)
                    app.world=w
                    w.next_spawn_at=math.inf
                    w.items=[]
                    w.cat.x=550
                    w.update_enemy=lambda enemy,dt:None
                    w.enemies=[Enemy(w.cat.x,w.cat.y+24,species='bee',spawn_grace=0)]
                    w.tick(.001,set())
                    assert w.cat.hurt_left==.65 and w.cat.hp==w.max_hp-1
                    name=f'sprites/cat/{CHARACTER_ART[key].skin}/hit.png'
                    spec=app.art.specs[name]
                    duration=spec['frames']/spec['fps']
                    for elapsed in (0,.11,.21,.31,.41,.6):
                        w.cat.hurt_left=.65-elapsed
                        poses.clear()
                        app.draw()
                        if elapsed<duration:
                            assert poses[-1][0]=='hit',(key,elapsed,poses)
                            assert abs(poses[-1][1]-elapsed)<1e-8
                            capture(out/f'{key}_hit_{elapsed:.2f}.png')
                        else:assert poses[-1][0]!='hit',(key,elapsed,poses)
                        image=app.art.image(name)
                        colors=[ctypes.c_uint8() for _ in range(3)]
                        p.SDL_GetTextureColorMod(image.texture,*[ctypes.byref(c) for c in colors])
                        assert [c.value for c in colors]==[255,255,255]
                    w.cat.hurt_left=.55
                    for mode in ('PAUSED','COUNTDOWN'):
                        w.mode=mode
                        w.countdown=3
                        w.update(.1)
                        poses.clear()
                        app.draw()
                        assert poses[-1][0]=='hit' and abs(poses[-1][1]-.1)<1e-8
                    w.mode='PLAYING'
                    x=w.cat.x
                    w.update(.02,{'right'})
                    assert w.cat.x>x and w.cat.hurt_left>0
                    w.cat.hp=0
                    w.begin_death()
                    poses.clear()
                    app.draw()
                    assert poses[-1][0]=='dead'
                print('SDL PASS: 5 cats; all 4 hit frames; normal pose resumes; pause/countdown freeze; movement continues; death wins; tint restored')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
