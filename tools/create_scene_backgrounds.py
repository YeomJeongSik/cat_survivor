"""Draw original autumn campus pixel backgrounds; no network or model required."""
from pathlib import Path
import random
import math
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SIZE = (568, 320)


def sky(draw):
    for y in range(225):
        t = min(1, y / 225)
        draw.line((0, y, 567, y), fill=tuple(round(a+(b-a)*t) for a,b in
                  zip((178,120,123), (250,198,139))))
    for x,y,w in ((30,51,93),(218,79,75),(386,43,123),(103,109,65),(455,121,90)):
        draw.polygon([(x,y),(x+9,y),(x+14,y-3),(x+26,y-3),(x+32,y-7),
                      (x+w-18,y-7),(x+w-9,y-3),(x+w,y-3),(x+w,y+2),(x,y+2)],
                     fill=(245,190,151))
        draw.line((x+19,y+3,x+w-14,y+3),fill=(253,211,164))


def building(draw,x,y,w,h,near=False):
    base=(151,104,91) if near else (172,131,113)
    shade=(111,81,79) if near else (145,111,103)
    draw.rectangle((x,y,x+w,y+h),fill=base)
    for row in range(y+7,y+h,6):
        draw.line((x,row,x+w,row),fill=shade)
        for col in range(x+(row//6%2)*9,x+w,18):
            draw.line((col,row-5,col,row),fill=shade)
    draw.rectangle((x-3,y-5,x+w+3,y),fill=shade)
    draw.line((x-3,y-5,x+w+3,y-5),fill=(227,178,135))
    for floor in range(y+12,y+h-12,29):
        for col in range(x+9,x+w-9,20):
            draw.rectangle((col-2,floor-2,col+11,floor+19),fill=(199,154,119))
            draw.rectangle((col,floor,col+9,floor+16),fill=shade)
            draw.rectangle((col+1,floor+1,col+7,floor+6),fill=(227,173,120))
            draw.line((col+4,floor,col+4,floor+16),fill=shade)
            draw.line((col,floor+9,col+9,floor+9),fill=shade)
            draw.line((col-2,floor+20,col+12,floor+20),fill=(227,178,135))
    for col in (x+1,x+w-4):
        draw.rectangle((col,y,col+3,y+h),fill=(195,150,119))


def crown(draw,rng,x,y,r,colors):
    for row in range(-r//2,r//2+1,2):
        width=int(r*math.sqrt(max(0,1-(row/(r/2))**2)))
        width=max(0,width+rng.randint(-2,2))
        draw.rectangle((x-width,y+row,x+width,y+row+1),fill=colors[0])
    # Dense small clusters stay inside a connected, shaded canopy.
    for _ in range(r*r//2):
        a,b=rng.randint(-r,r),rng.randint(-r//2,r//2)
        if a*a+4*b*b>r*r*.94:continue
        light=(-b/r+a/r*.2+.5)*len(colors)
        index=max(0,min(len(colors)-1,int(light+rng.choice((-1,0,0,1)))))
        w=rng.randint(1,4);h=rng.randint(1,2)
        draw.rectangle((x+a,y+b,x+a+w,y+b+h),fill=colors[index])
        if index>1:draw.point((x+a+1,y+b-1),fill=colors[index-1])


def tree(draw,rng,x,base,r,muted=False):
    colors=((143,111,94),(164,128,96),(187,146,103),(206,161,106)) if muted else \
           ((113,74,66),(169,102,62),(204,133,66),(232,167,77),(246,190,96))
    top=base-int(r*1.8)
    draw.polygon([(x-5,base),(x-3,top),(x+2,top),(x+5,base)],fill=(96,68,65) if not muted else (139,109,96))
    for dx in (-r//2,r//2):
        draw.line((x,top+r//2,x+dx,top+4),fill=colors[0],width=3)
    crown(draw,rng,x,top,r,colors)
    crown(draw,rng,x-r//2,top+r//3,r*2//3,colors)
    crown(draw,rng,x+r//2,top+r//3,r*2//3,colors)


def lamp(draw,x,base):
    draw.rectangle((x-1,base-49,x+1,base),fill=(83,62,62))
    draw.rectangle((x-3,base-2,x+3,base),fill=(83,62,62))
    draw.polygon([(x-5,base-58),(x+5,base-58),(x+3,base-49),(x-3,base-49)],fill=(251,206,127))
    draw.line((x-5,base-59,x+5,base-59),fill=(79,58,59),width=2)
    draw.line((x,base-58,x,base-49),fill=(128,88,67))
    draw.rectangle((x-3,base-62,x+3,base-61),fill=(79,58,59))


def bench(draw,x,y):
    draw.rectangle((x+4,y+9,x+7,y+24),fill=(65,51,54))
    draw.rectangle((x+51,y+9,x+54,y+24),fill=(65,51,54))
    for row in (y-12,y-6,y):
        draw.rectangle((x,row,x+58,row+4),fill=(151,94,67))
        draw.line((x,row,x+58,row),fill=(223,162,100))
    draw.polygon([(x,y+8),(x+58,y+8),(x+63,y+13),(x-5,y+13)],fill=(193,128,78))
    draw.line((x-5,y+14,x+63,y+14),fill=(83,58,56),width=2)
    for col in (x+5,x+53):
        draw.point((col,y-10),fill=(72,54,54))


def make_scene(kind):
    rng=random.Random(251125 if kind=='lobby' else 251126)
    image=Image.new('RGB',SIZE)
    d=ImageDraw.Draw(image)
    sky(d)
    # Distant campus ridge and copper roofs tie both viewpoints to the title.
    d.polygon([(0,176),(55,143),(91,155),(146,125),(203,147),(259,132),
               (317,152),(378,136),(442,156),(508,132),(568,157),(568,230),(0,230)],fill=(166,123,117))
    if kind=='lobby':
        building(d,355,99,185,106)
        building(d,326,132,43,73)
        building(d,74,140,91,65)
        d.rectangle((0,205,568,320),fill=(145,105,85))
        # Garden walk converges behind the resting cat; the deck stays horizontal.
        d.polygon([(255,206),(331,206),(442,320),(103,320)],fill=(187,140,106))
        for row in range(216,320,13):
            d.line((0,row,568,row),fill=(156,113,91))
            for col in range((row//13%2)*19,568,39):
                d.line((col,row-11,col,row),fill=(156,113,91))
        for x in (15,53,101,152,387,434,493,553):tree(d,rng,x,219,rng.randint(19,29))
        d.rectangle((0,231,184,243),fill=(106,77,69))
        d.rectangle((362,231,568,243),fill=(106,77,69))
        d.line((0,230,184,230),fill=(225,176,119),width=3)
        d.line((362,230,568,230),fill=(225,176,119),width=3)
        lamp(d,204,237);lamp(d,351,237)
        bench(d,400,244)
        # A quiet wooden terrace beneath the lobby portrait.
        d.polygon([(180,255),(329,255),(371,290),(144,290)],fill=(102,71,63))
        for row in range(258,289,5):
            left=180-(row-255);right=329+(row-255)
            d.line((left,row,right,row),fill=(171,116,80),width=3)
            d.line((left,row,right,row),fill=(207,150,96))
        d.line((145,290,370,290),fill=(226,170,109),width=2)
        d.polygon([(145,292),(370,292),(378,299),(137,299)],fill=(143,97,75))
        d.line((137,299,378,299),fill=(214,157,101))
        tree(d,rng,16,314,89);tree(d,rng,557,309,78)
    else:
        # Side-on open athletic grounds: architecture stays at the horizon.
        building(d,43,143,118,64)
        building(d,407,151,118,56)
        building(d,188,172,64,35)
        for x in range(-10,590,28):tree(d,rng,x,220,rng.randint(13,20),muted=True)
        d.rectangle((0,222,568,320),fill=(170,133,99))
        d.rectangle((0,224,568,237),fill=(182,143,105))
        d.line((0,224,568,224),fill=(211,170,117),width=2)
        # A low fence and running track establish a sports ground without fake platforms.
        d.line((0,214,568,214),fill=(141,111,93))
        d.line((0,220,568,220),fill=(141,111,93))
        for x in range(4,568,21):d.line((x,210,x,223),fill=(141,111,93))
        d.rectangle((0,247,568,270),fill=(176,124,94))
        for y in (250,259,268):d.line((0,y,568,y),fill=(201,156,117))
        d.rectangle((0,273,568,320),fill=(157,120,91))
        for _ in range(280):
            x,y=rng.randrange(568),rng.randrange(276,320)
            d.line((x,y,x+2,y),fill=(166,130,95))
        tree(d,rng,-8,254,46,muted=True);tree(d,rng,575,254,43,muted=True)
        lamp(d,22,234);lamp(d,547,234)
    for _ in range(110 if kind=='lobby' else 35):
        x,y=rng.randrange(568),rng.randrange(238,320)
        color=rng.choice(((204,144,75),(214,161,90),(160,102,64)))
        d.line((x,y,x+2,y),fill=color)
        d.point((x+1,y-1),fill=color)
    return image


if __name__=='__main__':
    for kind,name in (('lobby','lobby_garden_autumn_v1.png'),('play','play_grounds_autumn_v1.png')):
        image=make_scene(kind)
        assert image.size==SIZE and image.mode=='RGB'
        path=ROOT/'assets/menu'/name
        image.resize((1136,640),Image.Resampling.NEAREST).save(path)
        print(path.relative_to(ROOT))
