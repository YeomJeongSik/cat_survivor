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
    bottom=max(60,min(578-BAR_HEIGHT,cat.y+18))
    bars=[]
    if world.stats['unlock'] and cat.pierce_charges==0 and cat.special_cd>0:
        progress=max(0.,min(1.,1-cat.special_cd/world.stats['special_cooldown']))
        bars.append(('special',left,bottom,progress,(255,214,61)))
    if world.character_id not in ('witch','baby') and cat.ammo==0 and cat.ammo_cd>0:
        progress=max(0.,min(1.,1-cat.ammo_cd/world.stats['basic_cooldown']))
        bars.append(('basic',left+BAR_WIDTH+4,bottom,progress,(174,178,184)))
    return bars
