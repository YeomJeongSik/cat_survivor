"""Pack whole, newly authored character frames; never composite accessories.

Run with the installed art Python (Pillow), separate from the game environment.
"""
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'assets/characters/baby_integrated_v3'
STATES=('idle','walk','jump','fall','dash','attack','hit','dead','groom')
PALETTE=[(20,21,29),(75,49,39),(125,85,61),(211,158,113),
         (237,191,147),(249,216,178),(255,233,202),(255,247,229),
         (231,218,196),(224,162,174),(177,111,129),(221,142,146),
         (123,158,181),(87,122,147),(241,193,127),(202,149,95)]


def main():
    atlas_path=TARGET/'source/full_atlas_v1.png'
    atlas=Image.open(atlas_path).convert('RGBA')
    old=json.loads((ROOT/'output/nyangi_art_v11/assets_manifest.json').read_text(encoding='utf-8-sig'))
    old={Path(e['file']).stem:e for e in old['entries'] if '/baby/' in e['file']}
    palette=Image.new('P',(1,1))
    palette.putpalette(sum((list(c) for c in PALETTE),[])+list(PALETTE[0])*(256-len(PALETTE)))
    entries=[]
    for row,state in enumerate(STATES):
        spec=old[state]
        original=Image.open(ROOT/'output/nyangi_art_v11/png'/spec['file']).convert('RGBA')
        sheet=Image.new('RGBA',(64*spec['frames'],64))
        boxes=[]
        for frame in range(spec['frames']):
            cell=atlas.crop((round(frame*atlas.width/8),round(row*atlas.height/9),
                             round((frame+1)*atlas.width/8),round((row+1)*atlas.height/9)))
            alpha=cell.getchannel('A').point(lambda a:255 if a>=160 else 0)
            cell.putalpha(alpha)
            box=alpha.getbbox()
            if box is None:raise ValueError(f'Empty authored frame: {state}/{frame}')
            cell=cell.crop(box)
            old_box=original.crop((frame*64,0,(frame+1)*64,64)).getbbox()
            target_w=min(52,old_box[2]-old_box[0]+3)
            target_h=min(39,old_box[3]-old_box[1]+2)
            factor=min(target_w/cell.width,target_h/cell.height)
            size=(max(1,round(cell.width*factor)),max(1,round(cell.height*factor)))
            cell=cell.resize(size,Image.Resampling.NEAREST)
            alpha=cell.getchannel('A')
            rgb=cell.convert('RGB').quantize(palette=palette,dither=Image.Dither.NONE).convert('RGBA')
            rgb.putalpha(alpha)
            # Zero hidden RGB, and anchor the complete frame to the shared foot baseline.
            clean=Image.new('RGBA',size);clean.paste(rgb,(0,0),alpha)
            x=32-size[0]//2;y=58-size[1]
            sheet.paste(clean,(frame*64+x,y),alpha)
            boxes.append([x,y,x+size[0],58])
        path=TARGET/(state+'.png');sheet.save(path)
        entries.append({**{k:spec[k] for k in ('file','frames','fps','loop','frame_width','frame_height','pivot')},
                        'image':f'characters/baby_integrated_v3/{state}.png','authored_bounds':boxes,
                        'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    manifest={'authoring':'Whole character with integrated ribbon and pacifier redrawn together; no overlay components',
              'style_reference':'output/nyangi_art_v11/png/sprites/cat/baby',
              'source_atlas':'characters/baby_integrated_v3/source/full_atlas_v1.png',
              'palette':PALETTE,'entries':entries}
    (TARGET/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Packed',sum(e['frames'] for e in entries),'whole authored frames in',len(entries),'sheets')


if __name__=='__main__':main()
