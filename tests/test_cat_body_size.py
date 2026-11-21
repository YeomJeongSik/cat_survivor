import hashlib
import json
from pathlib import Path
import unittest
from test_character_transparency import rgba_rows
from test_witch_repaint import BODY

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'output/nyangi_art_v11'


class CatBodySizeTests(unittest.TestCase):
    def test_native_body_geometry_is_shared_without_counting_accessories(self):
        m=json.loads((ART/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.assertEqual(m['sizing_basis'],'cat_body_excluding_accessories')
        self.assertEqual(len(m['entries']),45)
        self.assertEqual(sum(e['frames'] for e in m['entries']),335)
        for e in m['entries']:
            with self.subTest(file=e['file']):
                self.assertEqual(e['normalization_scale'],1)
                self.assertEqual(e['body_scale'],1)
                self.assertEqual(e['pivot'],[32,58])
                path=ART/'png'/e['file']
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),e['sha256'])
                witch='/witch/' in e['file']
                width,height,rows=rgba_rows(path)
                _,_,source=rgba_rows(ROOT/e['reference_file' if witch else 'source_file'])
                self.assertEqual((width,height),(64*e['frames'],64))
                for i in range(e['frames']):
                    points=[]
                    for y,row in enumerate(rows):
                        for x in range(64):
                            k=(i*64+x)*4;pixel=row[k:k+4]
                            self.assertIn(pixel[3],(0,255))
                            if pixel[3]:
                                points.append((x,y))
                                if not witch:self.assertEqual(pixel,source[y][k:k+4])
                                elif tuple(pixel[:3]) in BODY:self.assertEqual(source[y][k+3],255)
                            else:self.assertEqual(pixel,b'\0\0\0\0')
                            if not witch:self.assertEqual(pixel[3],source[y][k+3])
                    self.assertEqual(max(y for x,y in points),57)
                    if witch and i==0 and e['file'].endswith('/idle.png'):
                        self.assertGreater(max(y for x,y in points)-min(y for x,y in points)+1,33)


if __name__=='__main__':unittest.main()
