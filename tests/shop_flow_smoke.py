"""Real SDL shop purchases, owned filtering and first-click result navigation."""
import copy
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture,INK
from game.model import WORLD_WIDTH,DEATH_SECONDS
from game.characters import CHARACTERS
from game.rewards import initial_character
from game.lobby import POTION_BAR

OUT=ROOT/'output/shop_flow'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.store.profile['gold']=5000;app.store.save_profile()
                records=[];text=app.art.text
                def checked_text(value,x,y,size=18,color=INK,center=False):
                    text(value,x,y,size,color,center)
                    label=app.art.labels[(value,size,color)]
                    left=x-label.w/2 if center else x
                    assert 0<=left and left+label.w<=960,(value,left,label.w)
                    assert 0<=y-label.h/2 and y+label.h/2<=640,(value,y,label.h)
                    records.append(value)
                app.art.text=checked_text
                def draw(name):
                    records.clear();app.draw();capture(OUT/(name+'.png'))
                def click_action(action):
                    rect=next(rect for rect,value,enabled in app.buttons if value==action and enabled)
                    app.click((rect[0]+rect[2])/2,(rect[1]+rect[3])/2)
                app.enter_lobby();app.lobby.open(app,'shop');app.lobby.shop_category='character'
                draw('cats_before')
                click_action(('lobby','buy_character','black'))
                assert app.lobby.purchase_offer=='black' and app.lobby.confirm is None
                draw('equip_question')
                click_action(('lobby','decline_purchased'))
                assert app.store.profile['selected_character_id']=='nabi'
                draw('owned_cat_hidden')
                assert ('lobby','buy_character','black') not in [action for rect,action,enabled in app.buttons]
                click_action(('lobby','buy_character','witch'));draw('equip_witch_question')
                click_action(('lobby','equip_purchased'))
                assert app.store.profile['selected_character_id']=='witch'
                app.lobby.shop_category='growth';draw('potion')
                before=copy.deepcopy(app.store.profile)
                click_action(('lobby','buy_exp_potion'))
                assert app.lobby.potion_order['count']==0 and app.store.profile==before
                draw('potion_quantity')
                app.lobby.action(app,('potion_step',1));draw('potion_quantity_one')
                click_action(('lobby','potion_buy'))
                assert app.store.profile['gold']==before['gold']-75
                assert app.store.profile['characters']['witch']['exp']==50
                assert app.store.profile['characters']['nabi']==before['characters']['nabi']
                assert app.lobby.confirm is None
                draw('potion_applied')
                grown=copy.deepcopy(app.store.profile['characters']['witch'])
                app.store.profile['characters']['witch'].update(level=50,exp=0,skill_points=100)
                draw('potion_max_level_disabled')
                assert not next(enabled for rect,action,enabled in app.buttons if action==('lobby','buy_exp_potion'))
                app.store.profile['characters']['witch']=grown
                for width,height in ((852,480),(1280,720)):
                    p.SDL_SetWindowSize(native.window,width,height);p.SDL_PumpEvents()
                    app.lobby.shop_category='growth';draw(f'potion_{width}')
                    app.lobby.shop_category='character';draw(f'cats_{width}')
                for key in CHARACTERS:app.store.profile['characters'].setdefault(key,initial_character())
                draw('all_cats_owned')
                assert not any(action[1]=='buy_character' for rect,action,enabled in app.buttons)
                app.lobby.close(app);app.start()
                for action,expected in (('start','PLAY'),('lobby','LOBBY')):
                    app.world.run_exp=50;app.world.run_gold=10
                    app.world.begin_death();app.update(DEATH_SECONDS+.01)
                    assert app.scene=='RESULT' and app.saved_result
                    draw(f'result_{action}_first_frame')
                    assert not any('저장 완료' in value or '합산 완료' in value for value in records)
                    click_action(action)
                    assert app.scene==expected
                print('SHOP SDL PASS: 50 EXP / 75 GOLD to selected cat, max-level disabled, owned cats hidden, yes/no equip, empty shop and two smaller/wider layouts')
                print('RESULT SDL PASS: restart and lobby both navigate on first click; final totals appear immediately without saved/counting messages')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
