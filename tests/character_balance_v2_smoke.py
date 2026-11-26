"""Real SDL verification of new HP/orb counts and skill copy at minimum size."""
import math
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.model import World
from game.rewards import initial_character
from tools.measure_balance import build


def main():
    out=ROOT/'output/balance_v2'
    out.mkdir(parents=True,exist_ok=True)
    p.open_canvas(1136,640,sync=False)
    p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,1136,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.show_play()
                for maximum in (False,True):
                    world=World(character_id='baby',skills=build('baby',50)['skills'] if maximum else {},
                                bonuses={'max_hp':6} if maximum else {})
                    app.world=world
                    world.next_spawn_at=math.inf
                    assert world.max_hp==(13 if maximum else 4)
                    p.SDL_SetWindowSize(native.window,852,480)
                    for _ in range(3):p.SDL_PumpEvents();app.draw();p.update_canvas()
                    app.draw();capture(out/f'baby_hp_{world.max_hp}_852.png')
                world=World(character_id='witch',skills=build('witch',50)['skills'])
                app.world=world
                for _ in range(100):world.collect_churu()
                world.shoot(True);world.update(.01)
                assert world.stats['orbs']==7 and len(world.orb_positions)==16
                app.draw();capture(out/'witch_16_orbs.png')
                app.store.profile['characters']['witch']=initial_character()
                app.store.profile['selected_character_id']='witch'
                app.enter_lobby();app.lobby.open(app,'skills')
                for node in ('orbs','growth'):
                    app.lobby.skill_id=node
                    app.draw();capture(out/f'witch_skill_{node}_852.png')
                print('SDL PASS: baby HP 4/13; witch 7 base +1 grown, 16 special; minimum-window skill copy')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
