"""Check actual subpixel animation and fixed floor pixels in the SDL renderer."""
import ctypes
import sys
import tempfile
import zlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native
from game.ui import SURFACE


def main():
    p.open_canvas(1136,640,sync=False);p.hide_lattice()
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                body=p.SDL_Rect(380,230,300,250)
                floor=p.SDL_Rect(300,488,400,56)
                body_pixels=ctypes.create_string_buffer(300*250*4)
                floor_pixels=ctypes.create_string_buffer(400*56*4)
                for key in app.intro.lobby_portraits:
                    moving=set();fixed=set()
                    for frame in range(120):
                        p.clear_canvas();p.draw_rectangle(0,0,1136,640,*SURFACE,filled=True)
                        app.intro.draw_lobby_cat(app.art,frame/60,key)
                        assert p.SDL_RenderReadPixels(native.renderer,body,p.SDL_PIXELFORMAT_RGBA32,body_pixels,1200)==0
                        assert p.SDL_RenderReadPixels(native.renderer,floor,p.SDL_PIXELFORMAT_RGBA32,floor_pixels,1600)==0
                        moving.add(zlib.crc32(body_pixels.raw));fixed.add(zlib.crc32(floor_pixels.raw))
                    assert len(moving)>60,(key,'motion quantized to integer pixels',len(moving))
                    assert len(fixed)==1,(key,'paws or lower tail moved')
                    print(key,len(moving),'distinct body frames; floor fixed')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
