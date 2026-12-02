"""One presentation object per committed equipment draw transaction."""
from bisect import bisect_right
from math import sin, tau

import pico2d as p

from .equipment import RULES, definition
from .visuals import CHEST_OPENING, NEW_BADGE, EQUIPMENT_ART
from .ui import ACCENT, INK, SECONDARY, SURFACE

RARITY_COLORS={'common':SECONDARY,'rare':(58,108,69),'unique':(126,68,137),'legendary':ACCENT}
LIGHT_COLORS={
    'common':(157,146,132), 'rare':(100,163,111),
    'unique':(157,107,193), 'legendary':(224,153,49),
}


def draw_light(x,y,color,pulse):
    for radius,strength in ((18,.18),(13,.36),(8,.68)):
        shade=tuple(round(base+(tone-base)*strength*pulse) for base,tone in zip(SURFACE,color))
        p.draw_circle(x,y,radius,*shade,filled=True)
    p.draw_line(x-11,y,x+11,y,255,251,233)
    p.draw_line(x,y-14,x,y+14,255,251,233)
    p.draw_circle(x,y,3,255,252,240,filled=True)


class GachaReveal:
    BOUNDS=(100,90,860,550)
    OPEN_TIME=.85
    LIGHT_TIME=.28
    ITEM_GAP=.15
    ITEM_APPEAR=.14

    def __init__(self,result):
        self.result=result
        self.clock=0.
        first=self.OPEN_TIME+self.LIGHT_TIME
        self.reveal_times=tuple(first+i*self.ITEM_GAP for i in range(len(result['items'])))
        self.duration=self.reveal_times[-1]+self.ITEM_APPEAR

    @property
    def revealed_count(self):
        return bisect_right(self.reveal_times,self.clock)

    @property
    def ready(self):
        return self.clock>=self.duration

    def skip(self):
        all_revealed=self.revealed_count==len(self.reveal_times)
        self.clock=self.duration
        return () if all_revealed else (self.result_cue,)

    @property
    def result_cue(self):
        return f'gacha_{self.result["highest_rarity"]}'

    def update(self,dt):
        before=self.revealed_count
        self.clock=min(self.duration,self.clock+dt)
        revealed=self.revealed_count
        if revealed==before:
            return ()
        # A slow frame can cross several slots. Play one cue for that frame.
        return (self.result_cue if revealed==len(self.reveal_times) else 'gacha_reveal',)

    def draw(self,app):
        art=app.art
        rarity=self.result['highest_rarity']
        app.modal(*self.BOUNDS)
        app.buttons=[]
        count=self.result['count']
        art.text('10연뽑 결과' if count==10 else '장비 뽑기 결과',480,518,25,ACCENT,True)
        if self.clock<self.OPEN_TIME:
            CHEST_OPENING[rarity].draw(art,480,330,self.clock)
            art.text('상자를 여는 중...',480,155,18,INK,True)
            art.text('클릭하면 모두 공개',480,121,14,SECONDARY,True)
            return
        CHEST_OPENING[rarity].draw(art,480,420,self.clock,scale=.54)
        if self.ready:
            art.text('최고 등급 · '+RULES['rarities'][rarity]['name'],480,486,16,SECONDARY,True)
        revealed=self.revealed_count
        for i,item in enumerate(self.result['items']):
            x=196+(i%5)*142 if count==10 else 480
            y=260-(i//5)*84
            spec=definition(item)
            if i>=revealed:
                pulse=.86+.14*sin(tau*(self.clock+i*.09))
                draw_light(x,y+49,LIGHT_COLORS[spec['rarity']],pulse)
                continue
            progress=min(1.,(self.clock-self.reveal_times[i])/self.ITEM_APPEAR)
            size=32-12*(1-progress)**3
            EQUIPMENT_ART.draw(art,item,x,y+49,app.ui_clock,size=size)
            art.text(RULES['types'][spec['type']]['name'],x,y+24,12,INK,True)
            art.text(RULES['rarities'][spec['rarity']]['name'],x,y+4,11,RARITY_COLORS[spec['rarity']],True)
            if item.get('is_new',False):
                NEW_BADGE.draw(art,x+43,y+62,scale=.83)
        art.text(f'{count}개 획득 · {self.result["cost"]:,} GOLD 사용',480,160,16,INK,True)
        if self.ready:
            app.button('확인',(335,102,625,142),('lobby','reveal_close'),primary=True)
        else:
            art.text('클릭하면 모두 공개',480,121,14,SECONDARY,True)
