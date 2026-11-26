"""A native SDL paw cursor: tracks the pointer even between rendered frames."""
import ctypes
import math
import pico2d as p


class PawCursor:
    def __init__(self):
        self.default=p.SDL_GetDefaultCursor()
        self.active=False
        surface=p.SDL_CreateRGBSurfaceWithFormat(0,32,32,32,p.SDL_PIXELFORMAT_RGBA32)
        if not surface:
            raise RuntimeError('Could not allocate paw cursor')
        try:
            pixels=(ctypes.c_ubyte*(surface.contents.pitch*32)).from_address(surface.contents.pixels)
            # Four toes and a soft central pad, with the same warm contour as the UI.
            pads=((5,14,3.5,5),(12,7,3.7,5),(21,7,3.7,5),(28,14,3.2,5),(16,23,9,7))
            for y in range(32):
                for x in range(32):
                    distance=min(math.hypot((x-cx)/rx,(y-cy)/ry) for cx,cy,rx,ry in pads)
                    color=(86,54,44,255) if distance<=1 else (0,0,0,0)
                    if distance<.72:color=(233,169,158,255)
                    offset=y*surface.contents.pitch+x*4
                    pixels[offset:offset+4]=color
            self.paw=p.SDL_CreateColorCursor(surface,12,2)
            if not self.paw:
                raise RuntimeError('Could not create paw cursor')
        finally:
            p.SDL_FreeSurface(surface)

    def set_menu(self,enabled):
        if enabled!=self.active:
            p.SDL_SetCursor(self.paw if enabled else self.default)
            self.active=enabled

    def close(self):
        p.SDL_SetCursor(self.default)
        p.SDL_FreeCursor(self.paw)
