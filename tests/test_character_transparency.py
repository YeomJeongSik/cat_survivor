"""Decode PNG pixels without adding an image dependency to the game environment."""
import hashlib
import json
from pathlib import Path
import struct
import unittest
import zlib

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'output/nyangi_art_v8'


def rgba_rows(path):
    raw=path.read_bytes()
    width,height,depth,color,compression,filtering,interlace=struct.unpack('>IIBBBBB',raw[16:29])
    if (depth,color,compression,filtering,interlace)!=(8,6,0,0,0):
        raise ValueError('Expected non-interlaced RGBA8 PNG')
    chunks=[];offset=8
    while offset<len(raw):
        size=int.from_bytes(raw[offset:offset+4],'big')
        if raw[offset+4:offset+8]==b'IDAT':chunks.append(raw[offset+8:offset+8+size])
        offset+=size+12
    stream=zlib.decompress(b''.join(chunks))
    stride=width*4
    previous=bytearray(stride)
    rows=[]
    for y in range(height):
        start=y*(stride+1);mode=stream[start]
        row=bytearray(stream[start+1:start+1+stride])
        for x in range(stride):
            left=row[x-4] if x>=4 else 0
            up=previous[x]
            corner=previous[x-4] if x>=4 else 0
            if mode==1:predict=left
            elif mode==2:predict=up
            elif mode==3:predict=(left+up)//2
            elif mode==4:
                p=left+up-corner
                distances=(abs(p-left),abs(p-up),abs(p-corner))
                predict=(left,up,corner)[distances.index(min(distances))]
            elif mode==0:predict=0
            else:raise ValueError('Unsupported PNG filter')
            row[x]=(row[x]+predict)&255
        rows.append(row);previous=row
    return width,height,rows


class CharacterTransparencyTests(unittest.TestCase):
    def test_every_frame_has_real_clean_alpha_and_common_geometry(self):
        manifest=json.loads((ART/'assets_manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(len(manifest['entries']),45)
        self.assertEqual(sum(e['frames'] for e in manifest['entries']),335)
        for e in manifest['entries']:
            with self.subTest(file=e['file']):
                path=ART/'png'/e['file']
                width,height,rows=rgba_rows(path)
                self.assertEqual((width,height),(64*e['frames'],64))
                self.assertEqual(e['pivot'],[32,58])
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),e['sha256'])
                self.assertEqual(hashlib.sha256((ROOT/e['source_file']).read_bytes()).hexdigest(),e['source_sha256'])
                for index in range(e['frames']):
                    points=[]
                    for y,row in enumerate(rows):
                        for x in range(64):
                            offset=(index*64+x)*4
                            alpha=row[offset+3]
                            self.assertIn(alpha,(0,255))
                            if alpha:
                                points.append((x,y))
                                self.assertTrue(0<x<63 and 0<y<63)
                            else:
                                self.assertEqual(row[offset:offset+4],b'\0\0\0\0')
                    self.assertTrue(points)
                    self.assertEqual(max(y for x,y in points),57)
                    if index==0 and e['file'].endswith('/idle.png'):
                        self.assertEqual(max(y for x,y in points)-min(y for x,y in points)+1,33)

    def test_all_characters_have_identical_animation_contracts(self):
        manifest=json.loads((ART/'assets_manifest.json').read_text(encoding='utf-8'))
        reference={Path(e['file']).name:e for e in manifest['entries'] if '/tobi_default/' in e['file']}
        self.assertEqual(len(reference),9)
        for e in manifest['entries']:
            for key in ('frames','fps','loop','frame_width','frame_height','pivot'):
                self.assertEqual(e[key],reference[Path(e['file']).name][key])


if __name__=='__main__':unittest.main()
