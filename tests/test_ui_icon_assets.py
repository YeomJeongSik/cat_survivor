"""UI downsampling preserves source coverage and does not introduce dark halos."""
import hashlib
import json
import unittest
from pathlib import Path
from test_character_transparency import rgba_rows
from game.equipment import RULES
from game.characters import CHARACTERS

ROOT=Path(__file__).resolve().parents[1]


class UIIconAssetTests(unittest.TestCase):
    def test_all_equipment_thumbnails_preserve_coverage_and_edge_colors(self):
        m=json.loads((ROOT/'assets/ui/equipment_icons32/manifest.json').read_text())
        self.assertEqual({Path(e['image']).stem for e in m['entries']},set(RULES['types']))
        for entry in m['entries']:
            src=ROOT/entry['source'];target=ROOT/'assets'/entry['image']
            self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(),entry['source_sha256'])
            _,_,source=rgba_rows(src);w,h,rows=rgba_rows(target)
            self.assertEqual((w,h),(32,32))
            for y in range(32):
                for x in range(32):
                    pixels=[source[yy][xx*4:xx*4+4] for yy in (2*y,2*y+1) for xx in (2*x,2*x+1)]
                    out=rows[y][4*x:4*x+4];alpha=sum(p[3] for p in pixels)
                    self.assertEqual(bool(out[3]),bool(alpha))
                    if alpha:
                        for channel in range(3):
                            self.assertLessEqual(abs(out[channel]-sum(p[channel]*p[3] for p in pixels)/alpha),3)

    def test_portraits_cover_every_character(self):
        sources=json.loads((ROOT/'assets/ui/cat_portraits64/manifest.json').read_text())
        current=json.loads((ROOT/'assets/menu/lobby_cats_brush_v1.json').read_text())['portraits']
        for key in CHARACTERS:
            self.assertEqual(sources[key]['source'],current[key]['image'])
            self.assertEqual(sources[key]['sha256'],hashlib.sha256((ROOT/'assets/menu'/current[key]['image']).read_bytes()).hexdigest())
            w,h,rows=rgba_rows(ROOT/f'assets/ui/cat_portraits64/{key}.png')
            self.assertEqual((w,h),(64,64))
            self.assertTrue(any(a for row in rows for a in row[3::4]))


if __name__=='__main__':unittest.main()
