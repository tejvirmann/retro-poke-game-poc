"""Shared helpers for the asset tools (run from anywhere; they add v5/ to sys.path)."""
import os
import sys

os.environ.setdefault("MUTE", "1")   # tools never play sound

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "v5"))
import pyxel  # noqa: E402
from PIL import Image  # noqa: E402
import engine  # noqa: E402


def init(w=engine.W, h=engine.H):
    engine.W, engine.H = w, h
    pyxel.init(w, h, title="tool", fps=30)
    engine.install_palette()


def grab(w, h):
    """Current screen as a PIL 'P' image with the game palette."""
    img = Image.frombytes("P", (w, h), bytes(pyxel.screen.data_ptr()))
    pal = []
    for c in engine.PALETTE:
        pal += [(c >> 16) & 255, (c >> 8) & 255, c & 255]
    img.putpalette(pal)
    return img


def to_rgba(img, key=None):
    """Convert to RGBA, making palette index KEY transparent."""
    key = engine.KEY if key is None else key
    rgb = img.convert("RGB")
    import numpy as np
    mask = Image.fromarray(((np.array(img) != key) * 255).astype("uint8"), "L")
    rgb.putalpha(mask)
    return rgb
