"""Refine lobby foliage only; preserve silhouettes, trunks and all other pixels."""
import hashlib
import random
from PIL import Image, ImageChops, ImageDraw
import create_scene_backgrounds as campus

ROOT = campus.ROOT
ORIGINAL_CROWN = campus.crown
LEAF_MASK = Image.new('L', campus.SIZE)


def leaf_cluster(draw, x, y, w, h, color):
    points = [(-1,-.2),(-.8,-.6),(-.4,-.6),(-.4,-1),(.2,-1),(.2,-.8),
              (.65,-.8),(.65,-.4),(1,-.4),(1,.2),(.7,.2),(.7,.6),
              (.2,.6),(.2,.9),(-.3,.9),(-.3,.6),(-.7,.6),(-.7,.2),(-1,.2)]
    draw.polygon([(round(x+a*w),round(y+b*h)) for a,b in points],fill=color)


def refined_crown(draw, rng, x, y, r, colors):
    original = Image.new('RGBA', campus.SIZE)
    ORIGINAL_CROWN(ImageDraw.Draw(original),rng,x,y,r,colors)
    mask = original.getchannel('A')
    LEAF_MASK.paste(ImageChops.lighter(LEAF_MASK,mask))
    layer = Image.new('RGBA',campus.SIZE)
    d = ImageDraw.Draw(layer)
    d.rectangle((0,0,*campus.SIZE),fill=colors[1])
    local = random.Random(x*321+y*17+r)
    # Broad interlocking leaf masses replace random bright/dark speckling.
    w=max(4,min(9,r//8));h=max(3,w*2//3)
    for row,cy in enumerate(range(y-r//2-3,y+r//2+5,h+2)):
        for cx in range(x-r-w,x+r+w,w+3):
            cx+=local.randint(-3,3)+(row%2)*w//2
            py=cy+local.randint(-h//2,h//2)
            shade=1 if py>y+r//5 else 2
            leaf_cluster(d,cx,py,w,h,colors[shade])
            leaf_cluster(d,cx+1,py-1,max(3,w-1),max(2,h-1),colors[shade+1])
            if local.random()<.8:
                leaf_cluster(d,cx+w//4,py-h//2,max(2,w//2),max(1,h//3),colors[shade+2])
    layer.putalpha(mask)
    draw._image.paste(layer,(0,0),layer)


if __name__=='__main__':
    old=Image.open(ROOT/'assets/menu/lobby_garden_autumn_v1.png').convert('RGB')
    expected=campus.make_scene('lobby').resize(old.size,Image.Resampling.NEAREST)
    assert ImageChops.difference(old,expected).getbbox() is None,'Original scene drifted'
    play=ROOT/'assets/menu/play_grounds_autumn_v1.png'
    play_hash=hashlib.sha256(play.read_bytes()).hexdigest()
    campus.crown=refined_crown
    new=campus.make_scene('lobby').resize(old.size,Image.Resampling.NEAREST)
    mask=LEAF_MASK.resize(old.size,Image.Resampling.NEAREST)
    diff=ImageChops.difference(old,new)
    outside=ImageChops.multiply(diff,Image.merge('RGB',(ImageChops.invert(mask),)*3))
    assert outside.getbbox() is None,'Pixels outside foliage changed'
    assert diff.getbbox() is not None
    path=ROOT/'assets/menu/lobby_garden_autumn_v2.png'
    new.save(path)
    assert hashlib.sha256(play.read_bytes()).hexdigest()==play_hash
    print('PASS: only foliage changed; trunks, branches, scenery and combat PNG preserved')
    print(path.relative_to(ROOT))
