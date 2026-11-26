"""Full-screen skill graph; prerequisites and spending stay in skills/Store."""
import math
import ctypes
import pico2d as p
import pico2d.pico2d as native
from .skills import CATALOG, offer
from .characters import CHARACTERS
from .ui import FRAME, SURFACE, ROW, INK, SECONDARY, ACCENT, PRIMARY, ERROR, LINE, rounded_rect

ROOT=(606,314)
COMMON={
    'hp':(455,430),'regen':(337,520),'leech':(455,535),'blood':(346,420),
    'dash':(418,302),'dash_cd':(319,331),'dash_range':(317,241),
    'jump':(355,145),'move':(455,195),'attack':(577,434),
    'crit':(555,535),'crit_damage':(655,535),
}
BASIC=((520,110),(620,95),(721,106),(811,146),(895,145))
SPECIAL=((780,350),(762,475),(874,514),(917,414),(915,309),(865,234),(714,236))
ICONS={
    'hp':'bell','regen':'leaf_cape','leech':'fish_charm','blood':'moon_bracelet',
    'dash':'boots','dash_cd':'hourglass','dash_range':'wind_scarf','jump':'wing_pin',
    'move':'sneakers','attack':'paw_glove','crit':'lightning_brooch','crit_damage':'star_pendant',
    'ammo':'hourglass','basic_damage':'paw_glove','free':'roller_skates','spread':'wing_pin',
    'size':'moon_badge','range':'moon_badge','interval':'hourglass','speed':'feather_pen',
    'orbs':'star_pendant','orbit_speed':'roller_skates','growth':'fish_charm',
    'stock':'hourglass','cost':'lucky_coin','minis':'star_pendant','mini_damage':'lightning_brooch',
    'special_size':'moon_badge','special_damage':'paw_glove','special_range':'wind_scarf',
    'double':'paw_glove','rush':'lightning_brooch','duration':'hourglass',
    'boost_speed':'roller_skates','boost_range':'moon_badge','recall':'magic_book',
    'final':'star_pendant','infection':'moon_bracelet','reset':'ninja_scroll','unlock':'magic_book',
}


def positions(character_id):
    nodes=CATALOG[character_id]
    result=dict(COMMON)
    for group,slots in (('basic',BASIC),('special',SPECIAL)):
        for node,point in zip((n for n in nodes if n['group']==group),slots):
            result[node['id']]=(795,75) if node['id']=='reset' else point
    return {n['id']:result[n['id']] for n in nodes}


def links(character_id):
    return [(parent,n['id'],required) for n in CATALOG[character_id]
            for parent,required in (n['parents'] or {'root':0}).items()]


def wrap_pixels(text,size,width,measure):
    lines=[]
    for paragraph in text.split('\n'):
        remaining=paragraph.strip()
        while remaining:
            end=1
            while end<len(remaining) and measure(remaining[:end+1],size)<=width:
                end+=1
            space=remaining[:end].rfind(' ')
            if end<len(remaining) and space>0:end=space
            lines.append(remaining[:end].rstrip())
            remaining=remaining[end:].lstrip()
    return lines


def detail_layout(art,node,rank,definitions):
    rows=[]
    def add(text,y,size,gap,color):
        lines=wrap_pixels(text,size,225,art.text_width)
        rows.extend((line,24,y-i*gap,size,color) for i,line in enumerate(lines))
        return y-len(lines)*gap
    for size in (15,14,13,12):
        rows.clear()
        y=add(node['name'],508,20,27,INK)-12
        y=add(node['description'],y,size,size+6,INK)-16
        current=node['levels'][rank-1] if rank else '아직 배우지 않음'
        y=add('현재  '+current,y,14,21,SECONDARY)-10
        next_effect=('강화 후  '+node['levels'][rank] if rank<len(node['levels']) else '최대 단계입니다.')
        add(next_effect,y,16,23,ACCENT)
        if min(row[2] for row in rows)>=215:break
    if len(node['parents'])>3:
        parents='연결된 전용 스킬을 모두 최대 단계까지 강화'
    else:
        parents=', '.join(f'{definitions[k]["name"]} Lv.{v}' for k,v in node['parents'].items()) or '없음'
    add('선행 조건  '+parents,186,13,18,SECONDARY)
    return rows


def draw(app,lobby,selected,character):
    art=app.art
    ranks=character.get('skills',{})
    nodes=CATALOG[selected]
    definitions={n['id']:n for n in nodes}
    points=positions(selected)
    node=definitions.get(lobby.skill_id,nodes[0]);lobby.skill_id=node['id']
    rank=ranks.get(node['id'],0)
    app.panel(4,4,956,636)
    rounded_rect(281,40,947,566,ROW,LINE,radius=10)
    app.button('뒤로',(20,575,257,619),('lobby','close'))
    art.text('스킬 트리',302,606,22,INK)
    art.text(f'{CHARACTERS[selected]["name"]} · Lv.{character["level"]}',480,606,16,SECONDARY)
    art.text(f'남은 포인트 {character["skill_points"]}',835,606,16,ACCENT,True)
    for i,(label,color) in enumerate((('강화 가능',ACCENT),('습득',PRIMARY),('선행 미충족',SECONDARY))):
        x=322+i*165
        p.draw_circle(x,580,4,*color,filled=True)
        art.text(label,x+12,580,12,color)
    # All real prerequisite edges are visible; selection emphasizes the relevant branch.
    sx,sy=ctypes.c_float(),ctypes.c_float()
    p.SDL_RenderGetScale(native.renderer,ctypes.byref(sx),ctypes.byref(sy))
    edge_width=2 if min(sx.value,sy.value)<1 else 1
    for parent,child,required in links(selected):
        a=ROOT if parent=='root' else points[parent];b=points[child]
        dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
        ux,uy=dx/length,dy/length
        related=child==node['id'] or parent==node['id']
        fulfilled=parent=='root' or ranks.get(parent,0)>=required
        color=ACCENT if related else LINE if fulfilled else (179,152,122)
        start=34 if parent=='root' else 25
        ax,ay=a[0]+ux*start,a[1]+uy*start
        bx,by=b[0]-ux*25,b[1]-uy*25
        for offset in range(edge_width):
            ox,oy=(0,offset) if abs(dx)>=abs(dy) else (offset,0)
            p.draw_line(ax+ox,ay+oy,bx+ox,by+oy,*color)
        if related:
            p.draw_line(bx,by,bx-ux*8-uy*4,by-uy*8+ux*4,*color)
            p.draw_line(bx,by,bx-ux*8+uy*4,by-uy*8-ux*4,*color)
    rounded_rect(ROOT[0]-33,ROOT[1]-33,ROOT[0]+33,ROOT[1]+33,SURFACE,SECONDARY,radius=33)
    app.intro.draw_portrait(art,selected,*ROOT,56,56)
    art.text(CHARACTERS[selected]['name'],ROOT[0],ROOT[1]-48,13,INK,True)
    for n in nodes:
        x,y=points[n['id']];level=ranks.get(n['id'],0)
        cost,reason=offer(selected,character,n['id'])
        focused=n['id']==node['id']
        locked=any(ranks.get(k,0)<v for k,v in n['parents'].items())
        color=PRIMARY if level else SECONDARY
        if locked:color=LINE
        if focused:color=ACCENT
        rounded_rect(x-24,y-24,x+24,y+24,SURFACE if level else ROW,color,radius=24)
        icon=f'sprites/equipment/{ICONS[n["id"]]}.png'
        if n['id']=='hp':art.draw('ui/heart_full.png',x,y,25,25)
        elif n['id']=='regen':art.sprite('sprites/items/bandage.png',x,y,0,scale=1.)
        else:art.draw(icon,x,y,32,32,alpha=.85 if locked else 1.)
        if focused:
            for dx in (-1,1):
                for dy in (-1,1):
                    p.draw_line(x+dx*29,y+dy*29,x+dx*22,y+dy*29,*ACCENT)
                    p.draw_line(x+dx*29,y+dy*29,x+dx*29,y+dy*22,*ACCENT)
        rounded_rect(x-23,y-41,x+23,y-23,SURFACE,LINE,radius=4)
        art.text(f'{level}/{len(n["costs"])}',x,y-32,14,INK,True)
        app.buttons.append(((x-26,y-26,x+26,y+26),('lobby','skill',n['id']),True))
    # Persistent details replace hover-only tooltips so the information remains readable.
    group={'common':'공용','basic':'기본 공격','special':'특수 스킬'}[node['group']]
    art.text(group+' · '+f'{rank}/{len(node["costs"])}',24,541,14,SECONDARY)
    key=(selected,node['id'],rank)
    if getattr(lobby,'skill_copy_key',None)!=key:
        lobby.skill_copy_key=key
        lobby.skill_copy=detail_layout(art,node,rank,definitions)
    for line,x,y,size,color in lobby.skill_copy:art.text(line,x,y,size,color)
    cost,reason=offer(selected,character,node['id'])
    app.button(f'{cost}포인트로 강화' if cost is not None else reason,(20,59,257,103),('lobby','skill_upgrade'),cost is not None,primary=True)
    text=(lobby.error or lobby.message)[:40] or '노드 선택 → 왼쪽에서 강화'
    art.text(text,303,23,13,ERROR if lobby.error else PRIMARY if lobby.message else SECONDARY)
