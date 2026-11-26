import json
import unittest
from pathlib import Path
from test_character_transparency import rgba_rows

ROOT=Path(__file__).resolve().parents[1]


class BabySpriteArtTests(unittest.TestCase):
    def test_all_states_keep_animation_contract_and_visible_accessories(self):
        source=json.loads((ROOT/'output/nyangi_art_v11/assets_manifest.json').read_text(encoding='utf-8-sig'))
        old={e['file']:e for e in source['entries'] if '/baby/' in e['file']}
        new=json.loads((ROOT/'assets/characters/baby_integrated_v3/manifest.json').read_text(encoding='utf-8-sig'))
        self.assertEqual({e['file'] for e in new['entries']},set(old))
        for entry in new['entries']:
            with self.subTest(state=entry['file']):
                for key in ('frames','fps','loop','pivot','frame_width','frame_height'):
                    self.assertEqual(entry[key],old[entry['file']][key])
                w,h,rows=rgba_rows(ROOT/'assets'/entry['image'])
                _,_,original=rgba_rows(ROOT/'output/nyangi_art_v11/png'/entry['file'])
                allowed={(0,0,0,0)}|{tuple(rgb)+(255,) for rgb in new['palette']}
                self.assertTrue(all(tuple(row[x:x+4]) in allowed for row in rows for x in range(0,len(row),4)))
                self.assertNotEqual(rows,original)
                def coat_blue(data):
                    values=[row[x+2] for row in data for x in range(0,len(row),4)
                            if row[x+3] and row[x]>180 and row[x]>row[x+1]+20 and row[x+1]>row[x+2]+20]
                    return sum(values)/len(values)
                self.assertGreater(coat_blue(rows),coat_blue(original)+25)
                self.assertEqual((w,h),(64*entry['frames'],64))
                for frame in range(entry['frames']):
                    pixels=[tuple(row[x*4:x*4+4]) for row in rows for x in range(frame*64,(frame+1)*64)]
                    self.assertGreaterEqual(sum(a and b>r+10 and b>g for r,g,b,a in pixels),1)
                    self.assertGreaterEqual(sum(a and r>g+20 and b>g for r,g,b,a in pixels),1)
                    self.assertTrue(all(a in (0,255) for r,g,b,a in pixels))
                    for y,row in enumerate(rows):
                        self.assertEqual(row[frame*256+3],0)
                        self.assertEqual(row[(frame*64+63)*4+3],0)
                        if y>57:self.assertFalse(any(row[frame*256+3:(frame+1)*256:4]))
                    # Frame baseline remains stable even though the complete cat was redrawn.
                    self.assertTrue(any(rows[57][frame*256+3:(frame+1)*256:4]))


if __name__=='__main__':unittest.main()
