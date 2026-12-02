"""World-space cooldown bars beside the player, visible only while unavailable."""
from .model import WORLD_WIDTH

BAR_WIDTH=6
BAR_HEIGHT=36
BAR_ALPHA=179


def cooldown_bars(world):
    cat=world.cat
    if cat.hp<=0 or world.mode not in ('PLAYING','PAUSED','COUNTDOWN'):
        return []
    left=cat.x+28
    if left+BAR_WIDTH*2+4>WORLD_WIDTH-2:left=cat.x-44
    left=max(2,left)
    bottom=max(2,min(578-BAR_HEIGHT,cat.y+18))
    bars=[]
    if world.stats['unlock'] and cat.pierce_charges==0 and cat.special_cd>0:
        progress=max(0.,min(1.,1-cat.special_cd/world.stats['special_cooldown']))
        bars.append(('special',left,bottom,progress,(255,214,61)))
    basic_progress=None
    if world.character_id=='baby':
        interval=world.stats['interval']
        if world.howl_progress<interval:
            basic_progress=world.howl_progress/interval
    elif world.character_id!='witch' and cat.ammo==0 and cat.ammo_cd>0:
        basic_progress=1-cat.ammo_cd/world.stats['basic_cooldown']
    if basic_progress is not None:
        progress=max(0.,min(1.,basic_progress))
        bars.append(('basic',left+BAR_WIDTH+4,bottom,progress,(174,178,184)))
    return bars


def dash_dots(world):
    cat=world.cat
    if cat.hp<=0 or world.mode not in ('PLAYING','PAUSED','COUNTDOWN'):
        return []
    full=cat.dash_charges==world.dash_max
    if full and cat.dash_ready_left<=0:return []
    alpha=.85 if not full else .9*min(1.,cat.dash_ready_left/.25)
    spacing=min(12,72/max(1,world.dash_max-1))
    half=(world.dash_max-1)*spacing/2
    center=max(half+7,min(WORLD_WIDTH-half-7,cat.x))
    y=max(7,min(573,cat.y-11))
    progress=max(0.,min(1.,1-cat.dash_cd/world.dash_cooldown))
    return [(center-half+i*spacing,y,i<cat.dash_charges,
             progress if i==cat.dash_charges else 0.,alpha) for i in range(world.dash_max)]
