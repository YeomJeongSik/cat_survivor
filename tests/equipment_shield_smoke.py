"""Capture real SDL equipment descriptions and timed protection feedback."""
import math
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.model import World,WORLD_WIDTH
from game.equipment import RULES


def main():
    before='--before' in sys.argv
    out=ROOT/'output/equipment_shield_v3'/('before' if before else 'after')
    out.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.enter_lobby()
                profile=app.store.profile
                profile['items']=[dict(id=k,definition=k+'_legendary',enhancement=10,stacks=10,locked=False) for k in RULES['types']]
                profile['unlocked_slots']=3
                profile['equipment_slots']=['leaf_cape','magic_book','moon_badge']
                app.lobby.panel='equipment'
                for key in ('moon_badge','wing_pin','ninja_scroll','magic_book'):
                    app.lobby.item_id=key
                    app.draw();capture(out/f'equipment_{key}.png')
                app.lobby.close(app)
                app.start()
                assert app.scene=='PLAY'
                for key in ('nabi','black','witch','ninja','baby'):
                    world=World(character_id=key,skills={'unlock':1})
                    app.world=world;world.items=[];world.next_spawn_at=math.inf
                    world.cat.x=WORLD_WIDTH/2
                    for label,remaining in (('protected',.4),('blink_dim',.09),('blink_bright',.065),('expired',0)):
                        world.cat.invincible=remaining
                        app.draw();capture(out/f'{key}_{label}.png')
                if not before:
                    app.world=World(bonuses={key:cap for key,cap in RULES['caps'].items()},skills={'hp':3,'dash':2,'unlock':1})
                    app.draw();capture(out/'maximum_hud.png')
                    p.SDL_SetWindowSize(native.window,852,480);p.SDL_PumpEvents()
                    app.draw();capture(out/'minimum_window.png')
                print(f'SDL captures: {out}')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
