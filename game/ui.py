"""Shared colors for the campus menus and HUD."""
from math import isqrt
import pico2d as p

INK = (239, 232, 218)
SECONDARY = (193, 184, 172)
FRAME = (24, 25, 29)
SURFACE = (40, 40, 45)
LINE = (100, 94, 91)
ROW = (49, 48, 52)
SELECTED = (70, 60, 55)
PRIMARY = (205, 145, 108)
ACCENT = (229, 191, 137)
REWARD = (236, 199, 88)
HUD = (29, 29, 34)
ERROR = (249, 164, 149)


def rounded_rect(left,bottom,right,top,fill,outline=None,radius=10):
    radius=min(radius,int((right-left)/2),int((top-bottom)/2))
    if outline is not None:
        rounded_rect(left,bottom,right,top,outline,radius=radius)
        rounded_rect(left+1,bottom+1,right-1,top-1,fill,radius=max(0,radius-1))
        return
    p.draw_rectangle(left,bottom+radius,right,top-radius,*fill,filled=True)
    for row in range(radius):
        inset=radius-isqrt(radius*radius-(radius-row-1)**2)
        p.draw_line(left+inset,bottom+row,right-inset,bottom+row,*fill)
        p.draw_line(left+inset,top-row,right-inset,top-row,*fill)
