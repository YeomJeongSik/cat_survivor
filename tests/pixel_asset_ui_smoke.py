"""Actual skill portraits, equipment sampling and native pixel sprite checks."""
import ctypes
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.characters import CHARACTERS
from game.equipment import RULES


def mode(image):
    value=ctypes.c_int()
    assert p.SDL_GetTextureScaleMode(image.texture,ctypes.byref(value))==0
    return value.value


def main():
    out=ROOT/'output/pixel_asset_ui'
    p.open_canvas(1136,640,sync=False);p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,1136,640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.enter_lobby();profile=app.store.profile
                profile['items']=[dict(id=k,definition=k+'_common',enhancement=0,stacks=0,locked=False) for k in RULES['types']]
                for width,height in ((1136,640),(852,480)):
                    p.SDL_SetWindowSize(native.window,width,height)
                    for _ in range(3):p.SDL_PumpEvents();app.draw();p.update_canvas()
                    for key in CHARACTERS:
                        profile['characters'].setdefault(key,dict(profile['characters']['nabi']))
                        profile['selected_character_id']=key
                        app.lobby.open(app,'skills')
                        with patch.object(app.intro,'draw_portrait',wraps=app.intro.draw_portrait) as portrait:
                            app.draw();assert portrait.call_args.args[1]==key
                        capture(out/f'skills_{key}_{width}.png');app.lobby.close(app)
                    app.lobby.open(app,'equipment');app.draw();capture(out/f'equipment_{width}.png');app.lobby.close(app)
                name='sprites/equipment/magic_book.png'
                app.art.draw(name,100,100,32,32)
                assert mode(app.art.images['ui/equipment_icons32/magic_book.png'])==p.SDL_ScaleModeLinear
                app.art.draw(name,100,100,96,96)
                assert mode(app.art.images[name])==p.SDL_ScaleModeNearest
                app.art.sprite('sprites/cat/tobi_default/idle.png',100,100,scale=2)
                assert mode(app.art.images['sprites/cat/tobi_default/idle.png'])==p.SDL_ScaleModeNearest
                print('PIXEL UI SDL PASS: 5 skill portraits, equipment, 2 sizes, thumbnail filtering, native pixel upscaling')
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
