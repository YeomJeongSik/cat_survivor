"""Capture the same title/lobby/combat states with disposable saves."""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from game.app import App, p, native, capture
from game.model import WORLD_WIDTH


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else 'after'
    output = ROOT / 'output/autumn_theme' / stage
    p.open_canvas(WORLD_WIDTH, 640, sync=False)
    p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer, WORLD_WIDTH, 640)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT / 'tests') as folder:
            app = App(folder)
            try:
                app.ui_clock = 2.75
                app.draw()
                capture(output / 'title.png')
                app.enter_lobby()
                app.draw()
                capture(output / 'lobby.png')
                app.lobby.open(app, 'equipment')
                app.draw()
                capture(output / 'equipment.png')
                app.lobby.close(app)
                app.start()
                app.world.cat.invincible = 999
                app.world.update(3)
                for species in ('magpie', 'squirrel', 'bee', 'snake'):
                    app.world.spawn_enemy(species)
                for width, height in ((1136, 640), (852, 480), (1280, 720)):
                    p.SDL_SetWindowSize(native.window, width, height)
                    for _ in range(3):
                        p.SDL_PumpEvents()
                        app.draw()
                        p.update_canvas()
                    app.draw()
                    capture(output / f'play_{width}.png')
                app.world.pause()
                app.draw()
                capture(output / 'pause.png')
                assert app.world.mode == 'PAUSED'
                print('THEME SDL PASS: title, lobby, equipment, combat at three sizes, pause')
            finally:
                app.close()
    finally:
        p.close_canvas()


if __name__ == '__main__':
    main()
