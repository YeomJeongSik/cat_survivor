"""Measure actual SDL text and interactive bounds using disposable save data."""
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.equipment import DEFINITIONS, item_name
from game.gacha import GachaReveal
from game.result_ui import RewardCountup
from game.skills import CATALOG
from game.rewards import initial_character
from game.model import WORLD_WIDTH
from game.ui import INK

OUT=ROOT/'output/ui_layout_rounding'


def overlaps(a,b):
    return min(a[2],b[2])-max(a[0],b[0])>0 and min(a[3],b[3])-max(a[1],b[1])>0


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    p.open_canvas(WORLD_WIDTH,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,WORLD_WIDTH,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                texts=[];controls=[];owner=None;issues=[];frames=0
                original_text=app.art.text
                original_button=app.button
                original_shade=app.shade

                def text(value,x,y,size=18,color=INK,center=False):
                    original_text(value,x,y,size,color,center)
                    label=app.art.labels[(value,size,color)]
                    left=x-label.w/2 if center else x
                    texts.append((value,(left,y-label.h/2,left+label.w,y+label.h/2),owner))

                def button(label,rect,action,enabled=True,**kwargs):
                    nonlocal owner
                    owner=rect
                    original_button(label,rect,action,enabled,**kwargs)
                    controls.append((label,rect))
                    owner=None

                def shade():
                    texts.clear();controls.clear();original_shade()

                app.art.text=text;app.button=button;app.shade=shade

                def check(name,screenshot=False,bounds=None):
                    nonlocal frames
                    texts.clear();controls.clear();app.draw();frames+=1
                    errors=[]
                    bounds=bounds or (app.lobby.bounds if app.lobby.panel else (0,0,960,640))
                    for label,box,parent in texts:
                        if not (0<=box[0]<=box[2]<=960 and 0<=box[1]<=box[3]<=640):
                            errors.append(('outside viewport',label,box))
                        if not (bounds[0]<=box[0] and box[2]<=bounds[2] and bounds[1]<=box[1] and box[3]<=bounds[3]):
                            errors.append(('outside window',label,box,bounds))
                        if parent and not (parent[0]+6<=box[0] and box[2]<=parent[2]-6 and parent[1]+3<=box[1] and box[3]<=parent[3]-3):
                            errors.append(('button text',label,box,parent))
                        for other,rect in controls:
                            if parent!=rect and overlaps(box,rect):errors.append(('text/button',label,other))
                    for i,(label,box,_) in enumerate(texts):
                        for other,rect,_ in texts[i+1:]:
                            if label==other and abs(box[0]-rect[0])<=4 and abs(box[1]-rect[1])<=4:continue
                            if overlaps(box,rect):errors.append(('text/text',label,other))
                    for i,(rect,action,_) in enumerate(app.buttons):
                        for other,second,_ in app.buttons[i+1:]:
                            if overlaps(rect,other):errors.append(('button/button',action,second))
                    if screenshot or errors and len(issues)<6:capture(OUT/f'{name}.png')
                    if errors:issues.append((name,errors))

                check('title',True)
                app.controls_popup=True;check('title_controls',True,(275,190,685,490));app.controls_popup=False
                app.enter_lobby()
                profile=app.store.profile;profile['gold']=123456789
                check('lobby',True)
                for name in ('settings','sound','controls','achievements','shop'):
                    app.lobby.open(app,name);check(name,True)
                    if name=='shop':
                        app.lobby.shop_category='character';check('shop_characters',True)
                    app.lobby.close(app)
                app.lobby.close(app)
                for key in CATALOG:profile['characters'][key]=initial_character()
                for key in CATALOG:
                    profile['selected_character_id']=key
                    app.lobby.open(app,'controls');check('controls_'+key,True)
                    app.lobby.close(app);app.lobby.close(app)
                app.lobby.open(app,'character')
                for key in CATALOG:
                    app.lobby.preview=key;check('character_'+key,True)
                app.lobby.close(app)
                items=[dict(id=str(i),definition=key,enhancement=10,stacks=10,locked=True,is_new=True)
                       for i,key in enumerate(DEFINITIONS)]
                profile.update(items=items,unlocked_slots=3,equipment_slots=[items[i]['id'] for i in range(3)])
                app.lobby.open(app,'equipment')
                for index,item in enumerate(items):
                    app.lobby.item_id=item['id'];app.lobby.page=index//5
                    check(f'gear_{index}',index==0)
                app.lobby.item_id=max(items,key=lambda item:app.art.text_width(item_name(item),17))['id']
                for action in ('equip','unequip','enhance','sell'):
                    app.lobby.gear_action(app,action);check('confirm_'+action,True)
                    app.lobby.confirm=None
                app.lobby.close(app)
                app.lobby.open(app,'shop')
                app.lobby.reveal=GachaReveal(dict(count=10,cost=1500,highest_rarity='legendary',items=items[:10]))
                check('reveal_opening',True)
                app.lobby.reveal.update(GachaReveal.OPEN_TIME);check('reveal_lights',True)
                app.lobby.reveal.update(app.lobby.reveal.duration);check('reveal_result',True)
                app.lobby.close(app);app.lobby.close(app)
                for key,nodes in CATALOG.items():
                    profile['selected_character_id']=key
                    character=profile['characters'][key];character.update(level=50,skill_points=100)
                    app.lobby.open(app,'skills')
                    for complete in (False,True):
                        character['skills']={n['id']:len(n['costs']) for n in nodes} if complete else {}
                        for node in nodes:
                            app.lobby.skill_id=node['id']
                            check(f'{key}_{node["id"]}_{int(complete)}',node['id']=='hp' and not complete)
                    app.lobby.close(app)
                p.SDL_SetWindowSize(native.window,852,480)
                for _ in range(3):p.SDL_PumpEvents();app.draw();p.update_canvas()
                app.lobby.open(app,'equipment');check('equipment_small',True)
                app.lobby.close(app)
                for key in profile['characters']:
                    profile['characters'][key]=initial_character()
                app.start();app.world.pause();check('pause',True,(285,120,675,495))
                app.exit_confirm=True;check('exit_confirm',True,(275,210,685,430));app.exit_confirm=False
                app.show_result();app.saved_result=True
                app.settlement=dict(character_id=app.world.character_id,level_before=1,level_after=50,skill_points_gained=100,
                                    survival_time=3600,raw_exp=16460,raw_gold=74074,combat_gold=111111,
                                    applied_exp=12345,exp_percent=150,gold_gained=123456,
                                    gold_percent=150,overflow_exp=12345,converted_gold=12345)
                app.result_countup=RewardCountup(app.settlement)
                check('result_base',True,(125,45,835,600))
                app.result_countup.update(app.result_countup.bonus_end+.3)
                check('result_conversion',True,(125,45,835,600))
                app.result_countup.skip()
                check('result',True,(125,45,835,600))
                if issues:
                    for name,errors in issues[:12]:print(name,errors[:8])
                assert not issues,f'{len(issues)} frames with layout collisions; see {OUT}'
                print(f'SDL PASS: {frames} frames; all 80 equipment names, five character trees at rank 0/max, menus, confirmation, gacha, pause/result, minimum window; no text/control collisions or window overflow')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
