from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch
from game.app import Art,p,native


class TextCacheTests(unittest.TestCase):
    def test_full_cache_evicts_one_label_and_keeps_other_cached_text(self):
        art=Art.__new__(Art)
        color=(1,2,3)
        art.labels={(f'old {i}',12,color):object() for i in range(300)}
        art.get_font=lambda size:SimpleNamespace(font=None)
        def image(texture):return SimpleNamespace(w=100,h=40,draw=Mock())
        with (patch.object(native,'renderer',None,create=True),
              patch.object(p,'TTF_RenderUTF8_Blended',return_value=1),
              patch.object(p,'SDL_CreateTextureFromSurface',return_value=2) as create,
              patch.object(p,'SDL_FreeSurface'),patch.object(p,'SDL_SetTextureScaleMode'),
              patch.object(p,'Image',side_effect=image)):
            for i in range(25):
                art.text(f'new {i}',10,20,12,color)
                self.assertEqual(len(art.labels),300)
            self.assertNotIn(('old 0',12,color),art.labels)
            self.assertIn(('old 25',12,color),art.labels)
            self.assertIn(('old 299',12,color),art.labels)
            art.text('new 24',10,20,12,color)
            self.assertEqual(create.call_count,25)


if __name__=='__main__':unittest.main()
