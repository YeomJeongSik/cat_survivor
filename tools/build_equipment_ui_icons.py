"""Preserve tiny equipment outlines with alpha-correct 32px UI thumbnails."""
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'output/nyangi_art_v7/png/sprites/equipment'
TARGET=ROOT/'assets/ui/equipment_icons32'


def main():
    TARGET.mkdir(parents=True,exist_ok=True)
    entries=[]
    for path in sorted(SOURCE.glob('*.png')):
        original=Image.open(path).convert('RGBA')
        # Premultiply alpha so transparent black cannot darken the reduced outline.
        thumb=original.convert('RGBa').resize((32,32),Image.Resampling.BOX).convert('RGBA')
        result=Image.new('RGBA',(32,32));result.paste(thumb,(0,0))
        dest=TARGET/path.name;result.save(dest)
        entries.append({'source':path.relative_to(ROOT).as_posix(),'image':dest.relative_to(ROOT/'assets').as_posix(),
                        'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                        'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
    (TARGET/'manifest.json').write_text(json.dumps({'size':32,'filter':'premultiplied-alpha area average','entries':entries},indent=2)+'\n')
    print('Built',len(entries),'UI thumbnails; original sprites preserved')
    portraits=json.loads((ROOT/'assets/menu/lobby_cats_brush_v1.json').read_text())['portraits']
    dest_dir=ROOT/'assets/ui/cat_portraits64';dest_dir.mkdir(parents=True,exist_ok=True)
    portrait_sources={}
    for character,meta in portraits.items():
        source=ROOT/'assets/menu'/meta['image']
        portrait_sources[character]={'source':meta['image'],'sha256':hashlib.sha256(source.read_bytes()).hexdigest()}
        image=Image.open(source).convert('RGBA')
        image=image.convert('RGBa')
        image.thumbnail((64,64),Image.Resampling.BOX)
        result=Image.new('RGBA',(64,64))
        result.paste(image.convert('RGBA'),((64-image.width)//2,(64-image.height)//2))
        result.save(dest_dir/(character+'.png'))
    (dest_dir/'manifest.json').write_text(json.dumps(portrait_sources,indent=2)+'\n')
    print('Built',len(portraits),'portraits from current lobby images')


if __name__=='__main__':main()
