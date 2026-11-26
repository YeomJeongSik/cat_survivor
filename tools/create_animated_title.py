"""Build rounded title lettering and independently pivoted ears/tail, locally."""
import json
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from create_title_wordmark import curve, FONT, SIZE, ROOT

INK, RIM, CREAM = '#674332', '#e1ad77', '#fff0d2'


def rounded_stroke(draw, points, radius, color):
    for x, y in points:
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color)


def expand(mask, radius):
    result = mask.copy()
    for index in range(48):
        angle = math.tau*index/48
        moved = Image.new('L', mask.size)
        moved.paste(mask, (round(radius*math.cos(angle)), round(radius*math.sin(angle))))
        result = ImageChops.lighter(result, moved)
    return result


def build():
    layers = {name: Image.new('RGBA', SIZE) for name in ('tail', 'ear_left', 'ear_right', 'base')}
    ears = [
        ([(187, 157), (178, 117), (167, 43), (188, 40)],
         [(188, 40), (207, 39), (258, 90), (286, 121)],
         [(204, 123), (197, 93), (190, 68), (204, 75)],
         [(204, 75), (218, 82), (239, 102), (252, 117)]),
        ([(642, 121), (673, 94), (726, 39), (743, 39)],
         [(743, 39), (762, 44), (763, 120), (761, 163)],
         [(679, 118), (698, 99), (724, 70), (733, 75)],
         [(733, 75), (741, 86), (744, 109), (744, 137)]),
    ]
    for name, (a, b, c, d) in zip(('ear_left', 'ear_right'), ears):
        draw = ImageDraw.Draw(layers[name])
        outline = curve(a)+curve(b)
        draw.polygon(outline, fill='#f1c28b')
        draw.line((outline[-1], outline[0]), fill=INK, width=18)
        rounded_stroke(draw, outline, 9, INK)
        draw.polygon(curve(c)+curve(d), fill='#d69282')
    tail = (curve([(872, 521), (1080, 604), (1075, 430), (1063, 354)])+
            curve([(1063, 354), (1048, 256), (933, 253), (953, 333)]))
    draw = ImageDraw.Draw(layers['tail'])
    rounded_stroke(draw, tail, 32, INK)
    rounded_stroke(draw, tail, 20, '#f1c28b')
    for y in (392, 438):
        rounded_stroke(draw, curve([(1046, y), (1055, y+5), (1076, y+4), (1082, y-2)]),
                       6, '#d89b65')
    for word, size, center, top, angles in [
        ('냥이', 306, 468, 112, (-2, 2)),
        ('서바이버', 194, 558, 425, (-2, 1, -1, 2)),
    ]:
        font = ImageFont.truetype(FONT, size)
        advances = [font.getlength(c) for c in word]
        x = center-sum(advances)/2
        for char, advance, angle in zip(word, advances, angles):
            mask = Image.new('L', (int(advance)+100, size+130))
            bbox = font.getbbox(char)
            ImageDraw.Draw(mask).text((50-bbox[0], 45-bbox[1]), char, font=font, fill=255)
            # Round the actual glyph corners, then build round rather than square borders.
            mask = mask.filter(ImageFilter.GaussianBlur(7)).point(lambda value: 255 if value>=120 else 0)
            glyph = Image.new('RGBA', mask.size)
            for alpha, color in ((expand(mask, 23), INK), (expand(mask, 10), RIM), (mask, CREAM)):
                glyph.alpha_composite(Image.composite(Image.new('RGBA', mask.size, color),
                                                      Image.new('RGBA', mask.size), alpha))
            glyph = glyph.rotate(angle, Image.Resampling.BICUBIC)
            layers['base'].alpha_composite(glyph, (round(x-50), top-45))
            x += advance
    draw = ImageDraw.Draw(layers['base'])
    for (ax, ay), (bx, by) in [((83, 228), (148, 247)), ((71, 272), (143, 271)),
                              ((81, 316), (149, 295)), ((791, 244), (861, 225)),
                              ((796, 270), (875, 269)), ((789, 296), (861, 317))]:
        points = curve([(ax, ay), (ax+(bx-ax)*.3, ay-3), (ax+(bx-ax)*.7, by-3), (bx, by)])
        rounded_stroke(draw, points, 8, INK)
        rounded_stroke(draw, points, 4, CREAM)
    folder = ROOT/'assets/menu/title_wordmark_v4'
    folder.mkdir(exist_ok=True)
    metadata = {'layers': []}
    pivots = {'tail': (872, 521), 'ear_left': (234, 140), 'ear_right': (704, 142)}
    preview = Image.new('RGBA', SIZE)
    for name, image in layers.items():
        preview.alpha_composite(image)
        l, t, r, b = image.getbbox()
        box = (max(0,l-24), max(0,t-24), min(SIZE[0],r+24), min(SIZE[1],b+24))
        assert 0 <= box[0] < box[2] <= SIZE[0] and 0 <= box[1] < box[3] <= SIZE[1]
        image = image.crop(box).convert('RGBa').filter(ImageFilter.GaussianBlur(.5)).convert('RGBA')
        image.save(folder/f'{name}.png')
        metadata['layers'].append({'name': name, 'box': box, 'pivot': pivots.get(name, (0, 0))})
    (folder/'layers.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    preview.save(ROOT/'assets/menu/title_wordmark_v4.png')
    print('Saved v4 preview, four transparent layers and pivot metadata.')


if __name__ == '__main__':
    build()
