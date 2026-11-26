"""Quiet title animation: a separate sleeping cat and slow autumn leaves."""
import json
import math
from pathlib import Path
import pico2d as p
import pico2d.pico2d as native
from .ui import painted_symbol, SECONDARY

ROOT=Path(__file__).resolve().parents[1]
LEAF_COUNT=28
TITLE_SCALE=.375
HAPPY_PORTRAITS_FOLDER='lobby_cats_happy_v1'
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


def lobby_cat_pivot(portrait):
    left,top,right,bottom=portrait['body_box']
    return (left+right)/2,bottom-.08*(bottom-top)


def lobby_cat_pose(clock,portrait,joy=0.):
    breath=math.sin(math.tau*clock/5.5)
    left,top,right,bottom=portrait['body_box']
    scale=260/(bottom-top)
    sy=scale*(1+.016*breath)
    width,height=portrait['size']
    sy+=joy*3/height
    pivot_x,pivot_y=lobby_cat_pivot(portrait)
    # One low pivot for the entire image; the paws are free to move with the body.
    return (483+(width/2-pivot_x)*scale,
            112+.08*260+(pivot_y-height/2)*sy,width*scale,height*sy)


def lobby_cat_point(clock,portrait,px,py,joy=0.,sway=0.):
    _,_,width,height=lobby_cat_pose(clock,portrait,joy)
    iw,ih=portrait['size']
    pivot_x,pivot_y=lobby_cat_pivot(portrait)
    dx,dy=(px-pivot_x)*width/iw,(py-pivot_y)*height/ih
    angle=math.radians(sway*joy*1.8)
    cosine,sine=math.cos(angle),math.sin(angle)
    return 483+dx*cosine-dy*sine,112+.08*260-dx*sine-dy*cosine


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
        self.happy_portraits={key:f'{HAPPY_PORTRAITS_FOLDER}/{key}.png' for key in self.lobby_portraits
                              if (ROOT/f'assets/menu/{HAPPY_PORTRAITS_FOLDER}/{key}.png').is_file()}
        self.pet_character=None
        self.pet_last=None
        self.pet_inside=False
        self.pet_joy=0.
        self.pet_expression=0.
        self.pet_sway=0.
        self.pet_distance=0.
        self.pet_hearts=[]

    def pet_box(self,clock,character_id):
        portrait=self.lobby_portraits[character_id]
        width,height=portrait['size']
        joy=self.pet_joy if self.pet_character==character_id else 0.
        corners=[lobby_cat_point(clock,portrait,x,y,joy,self.pet_sway)
                 for x in (0,width) for y in (0,height)]
        return (min(x for x,y in corners),min(y for x,y in corners),
                max(x for x,y in corners),max(y for x,y in corners))

    def pet_contains(self,position,clock,character_id):
        portrait=self.lobby_portraits[character_id]
        joy=self.pet_joy if self.pet_character==character_id else 0.
        _,_,width,height=lobby_cat_pose(clock,portrait,joy)
        iw,ih=portrait['size']
        pivot_x,pivot_y=lobby_cat_pivot(portrait)
        dx,dy=position[0]-483,112+.08*260-position[1]
        angle=math.radians(self.pet_sway*joy*1.8)
        cosine,sine=math.cos(angle),math.sin(angle)
        px=pivot_x+(dx*cosine+dy*sine)*iw/width
        py=pivot_y+(-dx*sine+dy*cosine)*ih/height
        return 0<=px<=iw and 0<=py<=ih

    def pet_press(self,position,clock,character_id):
        if self.pet_contains(position,clock,character_id):
            self.pet_character=character_id
            self.pet_last=position
            self.pet_inside=True
            self.pet_distance=0.
            return True
        return False

    def pet_motion(self,position,clock,character_id):
        if self.pet_last is None:return
        if character_id!=self.pet_character:
            self.pet_last=None
            self.pet_inside=False
            return
        was_inside=self.pet_inside
        self.pet_inside=self.pet_contains(position,clock,character_id)
        dx=position[0]-self.pet_last[0]
        distance=math.dist(position,self.pet_last)
        self.pet_last=position
        if not self.pet_inside or not was_inside:return False
        self.pet_joy=min(1.,self.pet_joy+distance/65)
        self.pet_sway=max(-1.,min(1.,dx/12))
        self.pet_distance+=distance
        if self.pet_distance>=32:
            self.pet_distance%=32
            if len(self.pet_hearts)<4:
                self.pet_hearts.append([position[0],self.pet_box(clock,character_id)[3]+10,0.])
        return distance>0

    def update_petting(self,dt,character_id,enabled):
        if not enabled or character_id!=self.pet_character:
            self.pet_last=None
            self.pet_inside=False
            self.pet_joy=self.pet_sway=0.
            self.pet_expression=0.
            self.pet_hearts.clear()
        else:
            self.pet_joy=max(0.,self.pet_joy-dt*.8)
            self.pet_expression+=(min(1.,self.pet_joy*2)-self.pet_expression)*(1-math.exp(-dt*14))
            self.pet_sway*=math.exp(-dt*9)
            for heart in self.pet_hearts:heart[2]+=dt
            self.pet_hearts[:]=[heart for heart in self.pet_hearts if heart[2]<.9]

    def draw_portrait(self,art,character_id,x,y,width,height):
        image=art.image('ui/cat_portraits64/'+character_id+'.png')
        p.SDL_SetTextureScaleMode(image.texture,p.SDL_ScaleModeLinear)
        scale=min(width/image.w,height/image.h)
        image.draw(x,y,image.w*scale,image.h*scale)

    def lobby_cat_layers(self,character_id):
        layers=[(self.lobby_portraits[character_id]['image'],1.)]
        if character_id in self.happy_portraits and self.pet_character==character_id and self.pet_expression>.001:
            layers.append((self.happy_portraits[character_id],self.pet_expression))
        return layers

    def draw_lobby_cat(self,art,clock,character_id):
        portrait=self.lobby_portraits[character_id]
        image=art.image('menu/'+portrait['image'])
        p.SDL_SetTextureScaleMode(image.texture,p.SDL_ScaleModeLinear)
        joy=self.pet_joy if self.pet_character==character_id else 0.
        x,y,width,height=lobby_cat_pose(clock,portrait,joy)
        destination=p.SDL_FRect(x-width/2,p.get_canvas_height()-y-height/2,width,height)
        pivot_x,pivot_y=lobby_cat_pivot(portrait)
        pivot=p.SDL_FPoint(pivot_x*width/image.w,pivot_y*height/image.h)
        for name,alpha in self.lobby_cat_layers(character_id):
            layer=art.image('menu/'+name)
            if (layer.w,layer.h)!=(image.w,image.h):
                raise ValueError(f'Lobby expression must match original canvas: {name}')
            p.SDL_SetTextureScaleMode(layer.texture,p.SDL_ScaleModeLinear)
            layer.opacify(alpha)
            try:
                p.SDL_RenderCopyExF(native.renderer,layer.texture,None,destination,
                                    self.pet_sway*joy*1.8,pivot,p.SDL_FLIP_NONE)
            finally:
                layer.opacify(1.)
        for hx,hy,age in self.pet_hearts:
            painted_symbol('heart',hx+math.sin(age*5)*4,hy+age*36,14*(1-age/.9))
        if joy>.12:
            art.text('골골골…',483,86,16,SECONDARY,True)
        else:
            art.text('고양이를 누른 채 자유롭게 쓰다듬어 주세요',483,86,12,SECONDARY,True)

    def draw_title(self,art,clock):
        for layer in self.title_layers:
            image=art.image('menu/title_wordmark_v4/'+layer['name']+'.png')
            p.SDL_SetTextureScaleMode(image.texture,p.SDL_ScaleModeLinear)
            x,top,width,height,px,py=title_layer_geometry(layer)
            destination=p.SDL_FRect(x,p.get_canvas_height()-top,width,height)
            pivot=p.SDL_FPoint(px,py)
            p.SDL_RenderCopyExF(native.renderer,image.texture,None,destination,
                                title_part_angle(layer['name'],clock),pivot,p.SDL_FLIP_NONE)

    def draw_leaves(self,clock,count=LEAF_COUNT):
        for index in range(count):
            x,y,angle=leaf_pose(index,clock)
            draw_leaf(x,y,5+index%4,angle,((209,139,65),(219,166,82),(180,99,55))[index%3])

    def draw(self,art,clock):
        self.draw_leaves(clock)
        image=art.image('menu/sleeping_cat_brush_v1.png')
        left,top,right,bottom=self.box
        image.clip_composite_draw(left,image.h-bottom,right-left,bottom-top,0,'',*cat_pose(clock,self.box))
