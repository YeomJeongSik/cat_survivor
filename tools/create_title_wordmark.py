"""Render the intro's Korean lettering locally; no font file is distributed."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SIZE = (1120, 760)
FONT = 'C:/Windows/Fonts/H2PORM.TTF'


def curve(points):
    a, b, c, d = points
    return [tuple((1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*c[k]+t**3*d[k]
                  for k in (0, 1)) for t in (i/60 for i in range(61))]


def build():
    image = Image.new('RGBA', SIZE)
    ink, rim = '#87614f', '#efd0a6'
    # Ears belong to the wordmark silhouette, rather than a second mascot.
    draw = ImageDraw.Draw(image)
    ears = [
        curve([(187, 157), (178, 117), (167, 43), (188, 40)])+
        curve([(188, 40), (207, 39), (258, 90), (286, 121)]),
        curve([(642, 121), (673, 94), (726, 39), (743, 39)])+
        curve([(743, 39), (762, 44), (763, 120), (761, 163)]),
    ]
    for outline in ears:
        draw.polygon(outline, fill='#f3cfa5')
        draw.line((outline[-1], outline[0]), fill=ink, width=14)
        for x, y in outline:
            draw.ellipse((x-7, y-7, x+7, y+7), fill=ink)
    draw.polygon(curve([(204, 123), (197, 93), (190, 68), (204, 75)])+
                 curve([(204, 75), (218, 82), (239, 102), (252, 117)]), fill='#dda99a')
    draw.polygon(curve([(679, 118), (698, 99), (724, 70), (733, 75)])+
                 curve([(733, 75), (741, 86), (744, 109), (744, 137)]), fill='#dda99a')
    # The last letter grows a curled tail; draw it behind the lettering.
    tail = (curve([(890, 533), (1080, 604), (1075, 430), (1063, 354)])+
            curve([(1063, 354), (1048, 256), (933, 253), (953, 333)]))
    for radius, color in ((30, ink), (20, '#f3cfa5')):
        for x, y in tail:
            draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color)
    for y in (392, 438):
        draw.line(curve([(1046, y), (1055, y+5), (1076, y+4), (1082, y-2)]),
                  fill='#e0b68f', width=11)
    for word, size, center, top, angles in [
        ('냥이', 306, 468, 112, (-2, 2)),
        ('서바이버', 194, 558, 425, (-2, 1, -1, 2)),
    ]:
        font = ImageFont.truetype(FONT, size)
        advances = [font.getlength(c) for c in word]
        x = center - sum(advances) / 2
        for index, (char, advance) in enumerate(zip(word, advances)):
            layer = Image.new('RGBA', (int(advance)+100, size+130))
            d = ImageDraw.Draw(layer)
            bbox = font.getbbox(char)
            origin = (50-bbox[0], 45-bbox[1])
            d.text(origin, char, font=font, fill=rim, stroke_width=19, stroke_fill=ink)
            d.text(origin, char, font=font, fill='#fff1db', stroke_width=9, stroke_fill=rim)
            layer = layer.rotate(angles[index], Image.Resampling.BICUBIC, expand=False)
            image.alpha_composite(layer, (round(x-50), top-45))
            x += advance
    draw = ImageDraw.Draw(image)
    for points in [((83, 228), (148, 247)), ((71, 272), (143, 271)),
                   ((81, 316), (149, 295)), ((791, 244), (861, 225)),
                   ((796, 270), (875, 269)), ((789, 296), (861, 317))]:
        (ax, ay), (bx, by) = points
        whisker = curve([(ax, ay), (ax+(bx-ax)*.3, ay-3),
                         (ax+(bx-ax)*.7, by-3), (bx, by)])
        draw.line(whisker, fill='#f6ddbc', width=9)
        for x, y in (whisker[0], whisker[-1]):
            draw.ellipse((x-4, y-4, x+4, y+4), fill='#f6ddbc')
    path = ROOT/'assets/menu/title_wordmark_v3.png'
    assert image.getbbox() and image.getbbox()[3] < SIZE[1]-15
    left, top, right, bottom = image.getbbox()
    image = image.crop((left-24, top-24, right+24, bottom+24))
    # Smooth subpixel edges in premultiplied space to avoid dark alpha fringes.
    image = image.convert('RGBa').filter(ImageFilter.GaussianBlur(.65)).convert('RGBA')
    image.save(path)
    return path


if __name__ == '__main__':
    print(build())
