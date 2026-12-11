"""Retro 3D playground built with Pyxel.

Run:  python main.py            (platformer)
      python main.py creature   (voxel antelope viewer)
Tab switches scenes in-game.
"""
import os
import sys
import pyxel
from engine import W, H, PALETTE
from platformer import Platformer
from creature import Creature


class App:
    def __init__(self):
        pyxel.init(W, H, title="retro-poke", fps=30, display_scale=4)
        pyxel.colors[:] = PALETTE
        self.scenes = [Platformer(), Creature()]
        self.cur = 1 if "creature" in sys.argv else 0
        self.frame = 0
        pyxel.run(self.update, self.draw)

    def update(self):
        self.frame += 1
        if pyxel.btnp(pyxel.KEY_Q):
            pyxel.quit()
        if pyxel.btnp(pyxel.KEY_TAB):
            self.cur = 1 - self.cur
        self.scenes[self.cur].update()

    def draw(self):
        self.scenes[self.cur].draw()
        shot = os.environ.get("SHOT")  # dev helper: SHOT=/path.png saves frame 20 and quits
        if shot and self.frame == 20:
            from PIL import Image
            data = bytes(pyxel.screen.data_ptr())
            img = Image.frombytes("P", (W, H), data)
            img.putpalette([c for col in PALETTE for c in ((col >> 16) & 255, (col >> 8) & 255, col & 255)])
            img.resize((W * 4, H * 4), Image.NEAREST).convert("RGB").save(shot)
            pyxel.quit()


if __name__ == "__main__":
    App()
