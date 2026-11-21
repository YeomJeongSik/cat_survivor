"""Real SDL coverage for skill spending, five character selection and attacks."""
from pathlib import Path
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.model import WORLD_WIDTH,Enemy
from game.skills import CATALOG,offer
from game.rewards import initial_character

OUTPUT=ROOT/'output/character_skills_verification'


def main():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False)
    p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.store.profile['gold']=5000
                app.enter_lobby()
                app.lobby.open(app,'shop')
                app.lobby.shop_category='character'
                app.draw();capture(OUTPUT/'shop_characters.png')
                for key in ('black','witch','ninja','baby'):
                    app.store.transact('buy_character',{'character_id':key})
                app.lobby.close(app)
                app.lobby.open(app,'character')
                app.draw();capture(OUTPUT/'five_characters.png')
                app.lobby.close(app)
                for key in CATALOG:
                    c=app.store.profile['characters'][key]
                    c.update(level=50,skill_points=100)
                app.store.save_profile()
                app.lobby.open(app,'skills')
                app.draw();capture(OUTPUT/'skills_before_upgrade.png')
                app.action(('lobby','skill_upgrade'),0)
                assert app.store.profile['characters']['nabi']['skills']=={'hp':1}
                app.draw();capture(OUTPUT/'skills_after_upgrade.png')
                app.lobby.close(app)
                for key in CATALOG:
                    app.store.select_character(key)
                    for _ in range(8):
                        for node in CATALOG[key]:
                            c=app.store.profile['characters'][key]
                            if offer(key,c,node['id'])[0] is not None:
                                app.store.transact('upgrade_skill',dict(character_id=key,skill_id=node['id']))
                    assert app.store.profile['characters'][key]['skill_points']==0
                    app.lobby.open(app,'skills')
                    app.lobby.skill_group='special'
                    app.lobby.page=1
                    app.draw();capture(OUTPUT/f'{key}_special_tree.png')
                    app.lobby.close(app)
                    app.start()
                    w=app.world
                    assert w.character_id==key and w.max_hp==5
                    w.next_spawn_at=float('inf')
                    w.cat.invincible=999
                    w.update_enemy=lambda enemy,dt:None
                    w.enemies=[Enemy(w.cat.x+90,w.cat.y+26,species='bee',max_hp=15)]
                    for _ in range(100):w.collect_churu()
                    w.aim=(w.cat.x+400,w.cat.y+26)
                    w.shoot(True);w.shoot()
                    w.update(3.05 if key=='baby' else .06 if key=='ninja' else .31 if key=='black' else .7)
                    app.draw();capture(OUTPUT/f'{key}_combat.png')
                    w.pause();app.draw()
                    app.enter_lobby()
                # The framework's minimum viewport keeps a centered 960-wide UI.
                p.SDL_SetWindowSize(native.window,852,480)
                app.lobby.open(app,'skills')
                app.draw();capture(OUTPUT/'skills_small_window.png')
                print('SDL PASS: purchase/select five characters, upgrade/save, all trees and attacks, small window')
            finally:
                app.close()
    finally:
        p.close_canvas()


if __name__=='__main__':main()
