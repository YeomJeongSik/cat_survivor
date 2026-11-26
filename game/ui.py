"""Warm painted UI surfaces, cached as SDL textures to keep frame rendering cheap."""
import ctypes
from collections import OrderedDict
from math import ceil, floor, isqrt
import pico2d as p
import pico2d.pico2d as native

INK = (75, 47, 39)
SECONDARY = (113, 78, 60)
FRAME = (86, 54, 44)
SURFACE = (247, 232, 209)
LINE = (143, 103, 79)
ROW = (234, 211, 181)
SELECTED = (224, 188, 147)
PRIMARY = (157, 83, 59)
ACCENT = (119, 61, 43)
REWARD = (233, 184, 100)
HUD = (241, 220, 190)
ERROR = (157, 51, 43)
LIGHT = (255, 245, 226)
_SURFACES = OrderedDict()


def clear_surfaces():
    _SURFACES.clear()


def _paint_surface(width,height,fill,outline,radius):
    texture=p.SDL_CreateTexture(native.renderer,p.SDL_PIXELFORMAT_RGBA8888,p.SDL_TEXTUREACCESS_TARGET,width,height)
    if not texture:raise RuntimeError('Could not create painted UI surface')
    image=p.Image(texture)
    target=p.SDL_GetRenderTarget(native.renderer)
    viewport=p.SDL_Rect()
    p.SDL_RenderGetViewport(native.renderer,ctypes.byref(viewport))
    sx,sy=ctypes.c_float(),ctypes.c_float()
    p.SDL_RenderGetScale(native.renderer,ctypes.byref(sx),ctypes.byref(sy))
    blend=ctypes.c_int()
    p.SDL_GetRenderDrawBlendMode(native.renderer,ctypes.byref(blend))
    try:
        if p.SDL_SetRenderTarget(native.renderer,texture):raise RuntimeError('Could not paint UI surface')
        p.SDL_RenderSetScale(native.renderer,1.,1.)
        p.SDL_RenderSetViewport(native.renderer,p.SDL_Rect(0,0,width,height))
        p.SDL_SetRenderDrawBlendMode(native.renderer,p.SDL_BLENDMODE_NONE)
        p.SDL_SetRenderDrawColor(native.renderer,0,0,0,0)
        p.SDL_RenderClear(native.renderer)
        edge=outline or fill
        # Stable edge variation is part of the brush shape, never frame-to-frame jitter.
        for row in range(height):
            corner=max(0,radius-min(row,height-1-row))
            inset=radius-isqrt(max(0,radius*radius-corner*corner)) if corner else 0
            left=min(width//2,inset+(row//7+width)%2)
            right=max(left,width-1-inset-(row//11+height)%2)
            p.SDL_SetRenderDrawColor(native.renderer,*edge,255)
            p.SDL_RenderDrawLine(native.renderer,left,row,right,row)
            stroke=2+(row//19)%2 if outline else 0
            if stroke<=row<height-stroke and right-left>stroke*2:
                p.SDL_SetRenderDrawColor(native.renderer,*fill,255)
                p.SDL_RenderDrawLine(native.renderer,left+stroke,row,right-stroke,row)
        # Sparse broad dry-brush marks stay at the margins, away from text.
        for index in range(1,max(1,width//80)):
            x=radius+index*63
            if x+24>=width-radius:break
            color=tuple(min(255,c+5) for c in fill)
            p.SDL_SetRenderDrawColor(native.renderer,*color,255)
            p.SDL_RenderDrawLine(native.renderer,x,5,x+24,5)
            color=tuple(max(0,c-4) for c in fill)
            p.SDL_SetRenderDrawColor(native.renderer,*color,255)
            p.SDL_RenderDrawLine(native.renderer,x-8,height-6,x+9,height-6)
    finally:
        p.SDL_SetRenderTarget(native.renderer,target)
        p.SDL_RenderSetScale(native.renderer,sx.value,sy.value)
        p.SDL_RenderSetViewport(native.renderer,viewport)
        p.SDL_SetRenderDrawBlendMode(native.renderer,blend.value)
    p.SDL_SetTextureBlendMode(texture,p.SDL_BLENDMODE_BLEND)
    p.SDL_SetTextureScaleMode(texture,p.SDL_ScaleModeLinear)
    return image


def rounded_rect(left,bottom,right,top,fill,outline=None,radius=10,alpha=1.):
    width,height=round(right-left),round(top-bottom)
    if width<=0 or height<=0:return
    radius=max(0,min(radius,width//2,height//2))
    key=(width,height,fill,outline,radius)
    if key not in _SURFACES:
        _SURFACES[key]=_paint_surface(*key)
        if len(_SURFACES)>128:_SURFACES.popitem(last=False)
    _SURFACES.move_to_end(key)
    image=_SURFACES[key]
    if alpha!=1.:image.opacify(alpha)
    try:
        image.draw((left+right)/2,(bottom+top)/2,width,height)
    finally:
        if alpha!=1.:image.opacify(1.)


def painted_symbol(kind,x,y,size,filled=True):
    """Small information icons share the UI's broad color shapes and brown contour."""
    if kind=='gold':
        rounded_rect(x-size/2,y-size/2,x+size/2,y+size/2,REWARD,FRAME,radius=round(size/2))
        p.draw_line(x-2,y-size*.23,x-2,y+size*.23,*PRIMARY)
        p.draw_line(x+2,y-size*.23,x+2,y+size*.23,*PRIMARY)
        return
    shape=((-0.48,.14),(-.42,.34),(-.23,.43),(0,.26),(.23,.43),(.42,.34),(.48,.14),(.38,-.08),(0,-.46),(-.36,-.09)) if kind=='heart' else ((0,.49),(.38,0),(0,-.49),(-.38,0))
    color=((195,100,84) if kind=='heart' else (93,146,157)) if filled else ROW
    points=[(x+a*size,y+b*size) for a,b in shape]
    edges=list(zip(points,points[1:]+points[:1]))
    for row in range(ceil(min(b for a,b in points)),floor(max(b for a,b in points))+1):
        hits=sorted(ax+(row-ay)*(bx-ax)/(by-ay) for (ax,ay),(bx,by) in edges if min(ay,by)<=row<max(ay,by))
        for left,right in zip(hits[::2],hits[1::2]):p.draw_line(left,row,right,row,*color)
    for a,b in edges:
        p.draw_line(*a,*b,*FRAME)
        p.draw_line(a[0],a[1]+1,b[0],b[1]+1,*FRAME)
