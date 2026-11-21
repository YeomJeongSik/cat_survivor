import hashlib
import json
from pathlib import Path
import unittest
from test_character_transparency import rgba_rows

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'output/nyangi_art_v9'


class WitchCutoutTests(unittest.TestCase):
    def test_cutout_cleans_every_frame_without_repainting_or_changing_timing(self):
        m=json.loads((ART/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.assertEqual(len(m['entries']),9)
        self.assertEqual(sum(e['frames'] for e in m['entries']),67)
        for e in m['entries']:
            with self.subTest(file=e['file']):
                self.assertTrue(e['file'].startswith('sprites/cat/witch/'))
                path=ART/'png'/e['file']
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),e['sha256'])
                for prefix in ('source','reference','previous'):
                    self.assertEqual(hashlib.sha256((ROOT/e[prefix+'_file']).read_bytes()).hexdigest(),e[prefix+'_sha256'])
                width,height,after=rgba_rows(path)
                _,_,before=rgba_rows(ROOT/e['previous_file'])
                self.assertEqual((width,height),(64*e['frames'],64))
                self.assertEqual(e['pivot'],[32,58])
                for frame in range(e['frames']):
                    shift=e['frame_alignment_offsets'][frame]
                    points=[];removed=0
                    for y in range(64):
                        for x in range(64):
                            k=(frame*64+x)*4
                            rgba=after[y][k:k+4]
                            self.assertIn(rgba[3],(0,255))
                            if rgba[3]:
                                points.append((x,y))
                                self.assertTrue(0<x<63 and 0<y<63)
                                self.assertTrue(0<=y+shift<64)
                                self.assertEqual(rgba,before[y+shift][k:k+4])
                            else:self.assertEqual(rgba,b'\0\0\0\0')
                            removed+=bool(before[y][k+3])-bool(rgba[3])
                    self.assertGreater(removed,0)
                    self.assertEqual(removed,e['removed_normalized_pixels'][frame])
                    self.assertEqual(max(y for x,y in points),57)
                previous=json.loads((ROOT/'output/nyangi_art_v8/assets_manifest.json').read_text(encoding='utf-8-sig'))
                old=next(n for n in previous['entries'] if n['file']==e['file'])
                for key in ('frames','fps','loop','frame_width','frame_height','pivot'):
                    self.assertEqual(e[key],old[key])


if __name__=='__main__':unittest.main()
