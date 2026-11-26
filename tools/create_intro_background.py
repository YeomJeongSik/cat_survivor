"""Original title-only pixel scene: campus gate at dusk, not a reused image."""
import hashlib
import math
import random
from PIL import Image, ImageDraw
import create_scene_backgrounds as campus
from refine_lobby_leaves import refined_crown, leaf_cluster


def make_intro():
    image=Image.new('RGB',campus.SIZE)
    d=ImageDraw.Draw(image)
    rng=random.Random(731125)
    for y in range(320):
        t=min(1,y/220)
        d.line((0,y,567,y),fill=tuple(round(a+(b-a)*t) for a,b in
               zip((161,109,117),(246,190,135))))
    # Low sun and long, broken clouds behind the entrance.
    for row in range(-23,24):
        width=int(math.sqrt(max(0,23**2-row**2)))
        d.line((371-width,108+row,371+width,108+row),fill=(250,208,151))
    for x,y,w in ((239,64,90),(431,89,112),(297,130,56),(99,107,85)):
        d.polygon([(x,y),(x+11,y),(x+11,y-3),(x+25,y-3),(x+25,y-5),
                   (x+w-21,y-5),(x+w-21,y-2),(x+w,y-2),(x+w,y+2),(x,y+2)],
                  fill=(233,172,140))
        d.line((x+14,y+3,x+w-12,y+3),fill=(250,207,155))
    d.polygon([(0,179),(95,153),(171,164),(238,144),(309,162),(375,145),
               (459,163),(523,148),(568,159),(568,240),(0,240)],fill=(156,113,110))
    # A small distant clock tower and low lecture hall, unique to this viewpoint.
    campus.building(d,409,143,110,76)
    d.rectangle((447,105,474,191),fill=(159,111,91))
    d.polygon([(442,105),(460,88),(479,105)],fill=(105,76,75))
    d.line((443,106,478,106),fill=(226,170,122),width=2)
    d.rectangle((452,112,469,132),fill=(208,160,116))
    d.rectangle((455,115,466,129),fill=(243,202,143))
    d.line((460,117,460,122,464,124),fill=(117,81,66),width=1)
    # Gate posts and wrought iron fence frame the receding avenue.
    d.rectangle((0,216,568,320),fill=(141,99,82))
    d.polygon([(315,205),(349,205),(433,320),(196,320)],fill=(187,139,104))
    for y in (220,233,250,272,300):
        left=315-(y-205)*1.03;right=349+(y-205)*.73
        d.line((round(left),y,round(right),y),fill=(159,113,90))
    for side in ((172,293),(374,568)):
        left,right=side
        d.line((left,191,right,191),fill=(91,69,66),width=2)
        d.line((left,208,right,208),fill=(91,69,66),width=2)
        for x in range(left,right,9):
            d.line((x,182,x,222),fill=(91,69,66))
            d.polygon([(x-2,184),(x,180),(x+2,184)],fill=(91,69,66))
    for x in (287,367):
        d.rectangle((x,158,x+13,226),fill=(136,90,76))
        for y in range(162,226,6):
            d.line((x,y,x+13,y),fill=(110,77,70))
        d.rectangle((x-3,155,x+16,160),fill=(212,160,112))
        d.rectangle((x-3,224,x+16,229),fill=(181,130,96))
        d.rectangle((x+2,162,x+4,222),fill=(187,134,97))
        d.rectangle((x+6,149,x+8,154),fill=(83,62,62))
        d.polygon([(x+2,138),(x+12,138),(x+10,149),(x+4,149)],fill=(251,206,127))
        d.line((x+1,137,x+13,137),fill=(79,58,59),width=2)
        d.line((x+7,139,x+7,148),fill=(128,88,67))
        d.rectangle((x+4,134,x+10,135),fill=(79,58,59))
    d.line((300,166,367,166),fill=(97,71,66),width=3)
    d.line((300,167,333,157,367,167),fill=(97,71,66),width=2)
    # Golden trees along the avenue use the approved grouped-leaf vocabulary.
    original_crown=campus.crown
    campus.crown=refined_crown
    try:
        for x,r,base in ((256,19,231),(399,24,232),(518,33,240),(557,40,246)):
            campus.tree(d,rng,x,base,r)
    finally:
        campus.crown=original_crown
    # Foreground shadow canopy creates quiet space behind the existing title.
    d.polygon([(0,0),(155,0),(193,28),(209,61),(225,91),(216,125),(211,151),
               (194,186),(205,226),(178,259),(202,320),(0,320)],fill=(60,45,53))
    for x,y,r in ((15,18,61),(86,12,54),(133,46,43),(93,92,42),
                  (25,120,54),(135,151,30),(157,205,25),(79,254,47),(27,298,52)):
        leaf_cluster(d,x,y,r,max(16,r*2//3),(68,47,55))
        leaf_cluster(d,x-5,y-8,max(12,r-12),max(10,r//2),(79,51,59))
    d.polygon([(22,320),(34,212),(30,128),(52,22),(62,0),(77,0),(62,103),
               (48,189),(53,255),(62,320)],fill=(48,39,46))
    d.line((45,174,93,104,136,81),fill=(48,39,46),width=7)
    d.line((50,121,21,64),fill=(48,39,46),width=5)
    d.line((35,300,43,218,39,155),fill=(93,58,61),width=2)
    # New close-up bench, its seat aligned to the existing sleeping-cat pivot.
    for x in (410,550):
        d.polygon([(x,248),(x+5,248),(x+9,320),(x+2,320)],fill=(64,49,50))
    for y in (215,226,237,248):
        d.rectangle((406,y,568,y+7),fill=(137,86,65))
        d.line((406,y,567,y),fill=(215,154,98))
        d.line((407,y+6,567,y+6),fill=(91,62,55))
        for x in (414,554):d.point((x,y+3),fill=(66,51,49))
    d.polygon([(403,263),(568,263),(568,277),(386,277)],fill=(174,111,75))
    for y in (264,269,274):d.line((402-(y-264),y,567,y),fill=(225,162,101))
    d.line((386,278,568,278),fill=(91,62,54),width=3)
    d.line((399,280,567,280),fill=(195,130,85))
    for _ in range(100):
        x=rng.randrange(200,568);y=rng.randrange(238,320)
        if x>385 and y<285:continue
        color=rng.choice(((201,136,69),(221,160,84),(165,107,66)))
        d.line((x,y,x+2,y),fill=color)
        d.point((x+1,y-1),fill=color)
    return image


if __name__=='__main__':
    protected=[campus.ROOT/'assets/menu'/name for name in
               ('lobby_garden_autumn_v2.png','play_grounds_autumn_v1.png','title_campus_clean_v2.png')]
    hashes=[hashlib.sha256(path.read_bytes()).hexdigest() for path in protected]
    image=make_intro().resize((1136,640),Image.Resampling.NEAREST)
    path=campus.ROOT/'assets/menu/intro_campus_gate_autumn_v1.png'
    assert image.mode=='RGB' and image.size==(1136,640)
    assert all(image.tobytes()!=Image.open(item).convert('RGB').tobytes() for item in protected)
    image.save(path)
    assert hashes==[hashlib.sha256(item.read_bytes()).hexdigest() for item in protected]
    print('PASS: original intro scene; existing background files unchanged')
    print(path.relative_to(campus.ROOT))
