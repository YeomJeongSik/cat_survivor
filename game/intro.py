"""Quiet title animation: a separate sleeping cat and slow autumn leaves."""
import json
import math
from pathlib import Path
import pico2d as p
import pico2d.pico2d as native

ROOT=Path(__file__).resolve().parents[1]
LEAF_COUNT=28
TITLE_SCALE=.375
LEAF=((-1,0),(-.4,.2),(-.55,.7),(-.15,.45),(0,1),(.15,.45),(.55,.7),
      (.4,.2),(1,0),(.5,-.3),(.6,-.65),(.15,-.5),(0,-.9),(-.15,-.5),(-.6,-.65),(-.5,-.3))


def cat_pose(clock,box):
    width=235*(1+.003*math.sin(math.tau*clock/5.5))
    height=235*(box[3]-box[1])/(box[2]-box[0])*(1+.016*math.sin(math.tau*clock/5.5))
    return 968,86+height/2,width,height


def title_part_angle(name,clock):
    if name=='tail':
        return 5*math.sin(math.tau*clock/4.8)
    if name not in ('ear_left','ear_right'):
        return 0.
    phase=(clock-(1.2 if name=='ear_left' else 3.4))%6.8
    if phase>=1.1:
        return 0.
    return (9 if name=='ear_left' else -8)*math.sin(math.pi*phase/1.1)**2*math.sin(math.tau*phase/1.1)



def title_layer_geometry(layer):
    left,top,right,bottom=layer['box']
    px,py=layer['pivot']
    return (40+left*TITLE_SCALE,565-top*TITLE_SCALE,
            (right-left)*TITLE_SCALE,(bottom-top)*TITLE_SCALE,
            (px-left)*TITLE_SCALE,(py-top)*TITLE_SCALE)



def lobby_cat_pose(clock,portrait):
    breath=math.sin(math.tau*clock/5.5)
    left,top,right,bottom=portrait['body_box']
    scale=260/(bottom-top)
    sy=scale*(1+.016*breath)
    width,height=portrait['size']
    split=round(bottom-.18*(bottom-top))
    drawn_height=(height-split)*scale+split*sy
    floor=112+(bottom-height)*scale
    return (483+(width/2-(left+right)/2)*scale,
            floor+drawn_height/2,width*scale,drawn_height)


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
        self.title_layers=json.loads((ROOT/'assets/menu/title_wordmark_v4/layers.json').read_text())['layers']
        self.box=json.loads((ROOT/'assets/menu/intro_brush_v1.json').read_text(encoding='utf-8'))['content_box']
        self.lobby_portraits=json.loads((ROOT/'assets/menu/lobby_cats_brush_v1.json').read_text(encoding='utf-8'))['portraits']

    def draw_portrait(self,art,character_id,x,y,width,height):
        image=art.image('ui/cat_portraits64/'+character_id+'.png')
        p.SDL_SetTextureScaleMode(image.texture,p.SDL_ScaleModeLinear)
        scale=min(width/image.w,height/image.h)
        image.draw(x,y,image.w*scale,image.h*scale)

    def draw_lobby_cat(self,art,clock,character_id):
        portrait=self.lobby_portraits[character_id]
        image=art.image('menu/'+portrait['image'])
        p.SDL_SetTextureScaleMode(image.texture,p.SDL_ScaleModeLinear)
        x,_,width,height=lobby_cat_pose(clock,portrait)
        left,top,right,bottom=portrait['body_box']
        scale=width/image.w
        split=round(bottom-.18*(bottom-top))
        lower_height=(image.h-split)*scale
        seam=112+(bottom-split)*scale
        # Keep paws and the lower tail rigid; breathe only above their shared seam.
        upper_height=height-lower_height
        # pico2d.clip_draw truncates the tiny breathing motion to integer pixels.
        upper_src=p.SDL_Rect(0,0,image.w,split)
        upper_dst=p.SDL_FRect(x-width/2,p.get_canvas_height()-seam-upper_height,width,upper_height)
        p.SDL_RenderCopyF(native.renderer,image.texture,upper_src,upper_dst)
        overlap=math.ceil(1/scale)
        lower_draw_height=lower_height+overlap*scale
        lower_src=p.SDL_Rect(0,split-overlap,image.w,image.h-split+overlap)
        lower_dst=p.SDL_FRect(x-width/2,p.get_canvas_height()-seam-overlap*scale,width,lower_draw_height)
        p.SDL_RenderCopyF(native.renderer,image.texture,lower_src,lower_dst)

    def draw_leaves(self,clock,count=LEAF_COUNT):
        for index in range(count):
            x,y,angle=leaf_pose(index,clock)
            draw_leaf(x,y,5+index%4,angle,((209,139,65),(219,166,82),(180,99,55))[index%3])

    def draw(self,art,clock):
        self.draw_leaves(clock)
        image=art.image('menu/sleeping_cat_brush_v1.png')
        left,top,right,bottom=self.box
        image.clip_composite_draw(left,image.h-bottom,right-left,bottom-top,0,'',*cat_pose(clock,self.box))

    def draw_title(self,art,clock):
        for layer in self.title_layers:
            image=art.image('menu/title_wordmark_v4/'+layer['name']+'.png')
            p.SDL_SetTextureScaleMode(image.texture,p.SDL_ScaleModeLinear)
            x,top,width,height,px,py=title_layer_geometry(layer)
            destination=p.SDL_FRect(x,p.get_canvas_height()-top,width,height)
            pivot=p.SDL_FPoint(px,py)
            p.SDL_RenderCopyExF(native.renderer,image.texture,None,destination,
                                title_part_angle(layer['name'],clock),pivot,p.SDL_FLIP_NONE)
