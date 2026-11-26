"""Readable text across the painted UI's main interactive states."""
import unittest
from game.ui import INK,SECONDARY,SURFACE,ROW,SELECTED,ACCENT,PRIMARY,LIGHT


def luminance(color):
    channels=[v/255 for v in color]
    values=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in channels]
    return sum(v*weight for v,weight in zip(values,(.2126,.7152,.0722)))


class PaintedContrastTests(unittest.TestCase):
    def test_body_secondary_and_action_labels_remain_readable(self):
        for ink,fill in ((INK,SURFACE),(SECONDARY,SURFACE),(INK,ROW),(ACCENT,SELECTED),(LIGHT,PRIMARY),(LIGHT,(165,88,61)),((109,90,74),(227,213,193))):
            with self.subTest(ink=ink,fill=fill):
                a,b=sorted((luminance(ink),luminance(fill)))
                self.assertGreaterEqual((b+.05)/(a+.05),4.5)


if __name__=='__main__':unittest.main()
