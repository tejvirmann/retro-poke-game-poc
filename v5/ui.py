"""Tiny pixel-text helpers (rect-based scaled text)."""
import pyxel
from engine import *


_GLYPHS = {}


def _runs(s):
    """Pixel runs (x, y, length) of a string in Pyxel's 4x6 font, cached."""
    if s not in _GLYPHS:
        img = pyxel.images[2]
        img.cls(0)
        img.text(0, 0, s, WHITE)
        runs = []
        for y in range(6):
            x = 0
            while x < len(s) * 4:
                if img.pget(x, y) != 0:
                    x0 = x
                    while x < len(s) * 4 and img.pget(x, y) != 0:
                        x += 1
                    runs.append((x0, y, x - x0))
                else:
                    x += 1
        _GLYPHS[s] = runs
    return _GLYPHS[s]


def text(x, y, s, col=WHITE, scale=2, shadow=BLACK):
    """Crisp scaled pixel text (rects), with an optional outline colour."""
    runs = _runs(s)
    if shadow is not None:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1)):
            for rx, ry, ln in runs:
                pyxel.rect(x + rx * scale + dx * scale, y + ry * scale + dy * scale, ln * scale, scale, shadow)
    for rx, ry, ln in runs:
        pyxel.rect(x + rx * scale, y + ry * scale, ln * scale, scale, col)


def ctext(y, s, col=WHITE, scale=3, shadow=BLACK):
    """Text centered horizontally on the screen."""
    text(W // 2 - len(s) * 2 * scale, y, s, col, scale, shadow)
