import hashlib
import json
from pathlib import Path
import unittest
from test_character_transparency import rgba_rows

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'output/nyangi_art_v10'
BODY={(26,30,40),(42,48,63),(64,74,92),(87,100,120),(113,128,148),(146,161,180),(178,190,205)}


class WitchRepaintTests(unittest.TestCase):
    def test_repaint_stays_inside_body_contour_with_clean_alpha(self):
        manifest=json.loads((ART/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.assertEqual(len(manifest['entries']),9)
        self.assertEqual(sum(e['frames'] for e in manifest['entries']),67)
        previous=json.loads((ROOT/'output/nyangi_art_v9/assets_manifest.json').read_text(encoding='utf-8-sig'))
        for e in manifest['entries']:
            with self.subTest(file=e['file']):
                path=ART/'png'/e['file']
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),e['sha256'])
                for prefix in ('source','reference'):
                    self.assertEqual(hashlib.sha256((ROOT/e[prefix+'_file']).read_bytes()).hexdigest(),e[prefix+'_sha256'])
                width,height,rows=rgba_rows(path)
                _,_,reference=rgba_rows(ROOT/e['reference_file'])
                self.assertEqual((width,height),(e['frames']*64,64))
                palette={tuple(c) for c in e['palette']}
                self.assertLessEqual(len(palette),13)
                for frame in range(e['frames']):
                    points=[]
                    for y,row in enumerate(rows):
                        for x in range(64):
                            k=(frame*64+x)*4;pixel=row[k:k+4]
                            self.assertIn(pixel[3],(0,255))
                            if not pixel[3]:
                                self.assertEqual(pixel,b'\0\0\0\0')
                                continue
                            points.append((x,y));color=tuple(pixel[:3])
                            self.assertIn(color,palette)
                            self.assertTrue(0<x<63 and 0<y<63)
                            if color in BODY:
                                # Fur can only occupy the matching original cat pose, never its background.
                                sx=int((x-6)*64/52);sy=int((y-10)*64/52)
                                self.assertTrue(0<=sx<64 and 0<=sy<64)
                                self.assertEqual(reference[sy][(frame*64+sx)*4+3],255)
                    self.assertEqual(max(y for x,y in points),57)
                    if frame==0 and e['file'].endswith('/idle.png'):
                        self.assertEqual(max(y for x,y in points)-min(y for x,y in points)+1,33)
                old=next(n for n in previous['entries'] if n['file']==e['file'])
                for key in ('frames','fps','loop','frame_width','frame_height','pivot'):
                    self.assertEqual(e[key],old[key])


if __name__=='__main__':unittest.main()
