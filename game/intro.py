"""Quiet title animation: a separate sleeping cat and slow autumn leaves."""
import json
import math
from pathlib import Path
import pico2d as p

ROOT=Path(__file__).resolve().parents[1]
LEAF_COUNT=28
LEAF=((-1,0),(-.4,.2),(-.55,.7),(-.15,.45),(0,1),(.15,.45),(.55,.7),
      (.4,.2),(1,0),(.5,-.3),(.6,-.65),(.15,-.5),(0,-.9),(-.15,-.5),(-.6,-.65),(-.5,-.3))


def cat_pose(clock,box):
    width=235*(1+.003*math.sin(math.tau*clock/5.5))
    height=235*(box[3]-box[1])/(box[2]-box[0])*(1+.016*math.sin(math.tau*clock/5.5))
    return 968,111+height/2,width,height


def leaf_pose(index,clock):
    return ((index*137+430-clock*3) % 1240)-40+math.sin(clock*.3+index)*20, \
           700-(index*71+clock*(9+index%4*2))%780, \
           index*.9+clock*(.18+index%3*.04)


def draw_leaf(x,y,size,angle,color):
    cosine,sine=math.cos(angle),math.sin(angle)
    points=[(x+(a*cosine-b*sine)*size,y+(a*sine+b*cosine)*size) for a,b in LEAF]
    for row in range(math.ceil(min(v for u,v in points)),math.floor(max(v for u,v in points))+1):
        hits=[]
        for (ax,ay),(bx,by) in zip(points,points[1:]+points[:1]):
            if min(ay,by)<=row<max(ay,by):hits.append(ax+(row-ay)*(bx-ax)/(by-ay))
        hits.sort()
        for left,right in zip(hits[::2],hits[1::2]):p.draw_line(left,row,right,row,*color)
    p.draw_line(x-cosine*size*.2,y-sine*size*.2,x+cosine*size*.55,y+sine*size*.55,150,89,49)


class Intro:
    def __init__(self):
        self.box=json.loads((ROOT/'assets/menu/intro_v2.json').read_text(encoding='utf-8'))['content_box']

    def draw(self,art,clock):
        for index in range(LEAF_COUNT):
            x,y,angle=leaf_pose(index,clock)
            draw_leaf(x,y,5+index%4,angle,((209,139,65),(219,166,82),(180,99,55))[index%3])
        image=art.image('menu/sleeping_cat_v1.png')
        left,top,right,bottom=self.box
        image.clip_composite_draw(left,image.h-bottom,right-left,bottom-top,0,'',*cat_pose(clock,self.box))
