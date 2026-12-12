"""Pink Sunset Isles (v5, 1280x720 native - 3x on a 4K screen).   python v5/main.py   |   SHOT=out.png [MODE=viewer|play] for a dev screenshot."""
import os
import sys
import pyxel
from engine import W, H, install_palette
from game import Game


class App:
    def __init__(self):
        pyxel.init(W, H, title="Pink Sunset Isles", fps=30, display_scale=None)
        install_palette()
        self.game = Game()
        self.frame = 0
        if os.environ.get("CHAR"):
            self.game.ci = int(os.environ["CHAR"])
        if os.environ.get("MODE") == "race":
            self.game.start_race()
        elif os.environ.get("MODE") in ("play", "viewer"):
            self.game.mode = os.environ["MODE"]
            if self.game.mode == "viewer":
                self.game.anim_override = os.environ.get("ANIM", "walk")
                self.game.cam.yaw = 3.14 + 0.5
        pyxel.run(self.update, self.draw)

    def update(self):
        self.frame += 1
        if pyxel.btnp(pyxel.KEY_Q):
            pyxel.quit()
        self.game.update()

    def draw(self):
        self.game.draw()
        shot = os.environ.get("SHOT")
        n = int(os.environ.get("SHOT_FRAME", "30"))
        if shot and self.frame == n:
            from PIL import Image
            from engine import PALETTE
            data = bytes(pyxel.screen.data_ptr())
            img = Image.frombytes("P", (W, H), data)
            pal = []
            for c in PALETTE:
                pal += [(c >> 16) & 255, (c >> 8) & 255, c & 255]
            img.putpalette(pal)
            img.resize((W, H), Image.NEAREST).convert("RGB").save(shot)
            pyxel.quit()


if __name__ == "__main__":
    App()
