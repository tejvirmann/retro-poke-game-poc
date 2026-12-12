"""Five rigged voxel characters sharing one animation rig.

Every character is a dict of rigid groups (body, head, earL/earR, tail, leg0..leg3) plus pivots.
Bipeds use leg0/leg1 as feet and leg2/leg3 as arms/flippers.
Detail boxes (eyes, patches...) only emit their outward faces (`keep=`) so nothing shows through the
back of the head: that was the "face visible from behind" bug in v2/v3.
"""
import math
import numpy as np
from engine import *

CELL = 0.15      # voxel size for big parts
DC = 0.08        # voxel size for details
FRONT, BACK, TOP, RIGHT, LEFT = (4,), (5,), (2,), (0,), (1,)
D = -0.3         # depth bias for surface details

SH = {
    ORANGE: ORANGE_D, WHITE: CREAM_D, CREAM: CREAM_D, NAVY: BLACK, STONE_L: STONE_D, ACCENT: BLOS_D,
    BLOS_L: BLOS_D, BLOS_W: BLOS_L, GOLD: GOLD_D, LAMP: GOLD, WATER_L: WATER, BLACK: BLACK,
    ORANGE_D: DIRT_D, STONE_D: NAVY, DIRT_M: DIRT_D, CREAM_D: STONE_D, WATER: WATER_D,
}


def T(c):
    return (c, c, SH.get(c, c))


def B(c, s, col, cell=CELL, alt=None, p=0.0, seed=0, keep=None, bias=0.0):
    cols = T(col) if isinstance(col, int) else col
    if isinstance(alt, int):
        alt = T(alt)
    return box(c, s, cols, cell, alt, p, seed, bias, keep=keep)


def eyes(y, z, dx, col=BLACK, size=(0.12, 0.16), seed=1, glint=True, white=None):
    out = []
    for s in (-1, 1):
        if white:
            out.append(B((s * dx, y, z), (size[0] + 0.1, size[1] + 0.08, 0.04), white, DC, keep=FRONT, bias=D))
        out.append(B((s * dx, y - 0.01, z + 0.02), (size[0], size[1], 0.04), col, DC, keep=FRONT, bias=D * 2))
        if glint:
            out.append(B((s * dx + 0.03, y + size[1] * 0.25, z + 0.05), (0.04, 0.05, 0.03), WHITE, 0.04, keep=FRONT, bias=D * 3))
    return out


class Character:
    def __init__(self, name, blurb, groups, piv, scale, hw, ph, legamp=1.0, tail_amp=1.0):
        self.name, self.blurb, self.g, self.piv = name, blurb, groups, piv
        self.scale, self.hw, self.ph, self.legamp, self.tail_amp = scale, hw, ph, legamp, tail_amp

    def pose(self, pos, yaw, anim, t, air=0.0):
        sw, bob, head, ear, tail = 0.0, 0.0, 0.0, 0.0, 0.0
        legs = [0.0] * 4
        if anim == "idle":
            bob = math.sin(t * 0.08) * 0.015
            head = math.sin(t * 0.04) * 0.05
            ear = math.sin(t * 0.2) * 0.12 * (1 if (t // 90) % 3 == 0 else 0.2)
            tail = math.sin(t * 0.15) * 0.3
        elif anim in ("walk", "run"):
            f, a = (0.3, 0.55) if anim == "walk" else (0.62, 0.95)
            ph = t * f
            legs = [math.sin(ph) * a, -math.sin(ph) * a, -math.sin(ph) * a, math.sin(ph) * a]
            bob = abs(math.sin(ph)) * (0.04 if anim == "walk" else 0.14)
            head = math.sin(ph * 2) * 0.05 - (0.12 if anim == "run" else 0)
            ear = math.sin(ph * 2) * 0.3
            tail = math.sin(ph) * 0.4
        elif anim == "eat":
            head = 1.0 + math.sin(t * 0.3) * 0.1
            ear = math.sin(t * 0.3) * 0.2
            tail = math.sin(t * 0.2) * 0.2
        elif anim == "jump":
            up = air > 0
            legs = [-0.8, -0.8, 0.7, 0.7] if up else [-0.4, -0.4, 0.35, 0.35]
            head = -0.3 if up else 0.15
            ear = -0.7 if not up else 0.3
            tail = 0.5
        legs = [l * self.legamp for l in legs]
        if self.piv.get("biped"):
            head *= 0.3
        R_yaw = rot_y_m(yaw) * self.scale
        Tr = np.asarray(pos, float) + np.array([0, bob * self.scale, 0])
        piv = self.piv

        def put(fs, chain):
            for rx, pv in chain:
                fs = fs.moved(rot_x_m(rx), pv)
            return fs.moved(R_yaw, (0, 0, 0), Tr)

        parts = [put(self.g["body"], [])]
        if "tail" in self.g:
            parts.append(put(self.g["tail"], [(tail * self.tail_amp, piv["tail"])]))
        parts.append(put(self.g["head"], [(head, piv["head"])]))
        for nm, sgn in (("earL", 1), ("earR", -1)):
            if nm in self.g:
                parts.append(put(self.g[nm], [(ear * sgn, piv[nm]), (head, piv["head"])]))
        for i in range(4):
            k = f"leg{i}"
            if k in self.g:
                parts.append(put(self.g[k], [(legs[i], piv[k])]))
        return FaceSet.concat(parts)


# --------------------------------------------------------------------------- deer
def make_deer():
    g = {}
    PATCH = (DIRT_M, DIRT_M, DIRT_D)
    g["body"] = FaceSet.concat([
        B((0, 1.0, -0.1), (0.9, 0.8, 1.15), (ORANGE, ORANGE, ORANGE_D), CELL, (ORANGE_D, ORANGE_D, DIRT_D), 0.16, 1),
        B((0, 0.68, -0.1), (0.92, 0.26, 1.0), (CREAM, CREAM, CREAM_D), CELL, (CREAM_D,) * 3, 0.12, 2, keep=(0, 1, 3), bias=D),
        B((0, 1.0, 0.5), (0.86, 0.62, 0.18), (CREAM, CREAM, CREAM_D), CELL, (CREAM_D,) * 3, 0.12, 3, keep=FRONT, bias=D),
        B((-0.47, 1.12, -0.25), (0.06, 0.34, 0.55), PATCH, DC, keep=LEFT, bias=D),
        B((0.47, 1.12, -0.25), (0.06, 0.34, 0.55), PATCH, DC, keep=RIGHT, bias=D),
        B((0, 1.42, -0.1), (0.6, 0.06, 0.8), PATCH, DC, keep=TOP, bias=D),
        B((0, 1.3, 0.45), (0.5, 0.62, 0.5), (ORANGE, ORANGE, ORANGE_D), CELL, (ORANGE_D,) * 3, 0.15, 7),
        B((0, 1.2, 0.72), (0.42, 0.4, 0.06), (CREAM, CREAM, CREAM_D), DC, keep=FRONT, bias=D),
    ])
    g["tail"] = FaceSet.concat([B((0, 1.2, -0.78), (0.2, 0.34, 0.18), CREAM, 0.1), B((0, 1.04, -0.8), (0.16, 0.1, 0.16), NAVY, 0.1)])
    head = [
        B((0, 1.82, 0.78), (0.82, 0.72, 0.72), (ORANGE, ORANGE, ORANGE_D), CELL, (ORANGE_D,) * 3, 0.12, 11),
        B((0, 2.18, 0.9), (0.38, 0.05, 0.3), PATCH, DC, keep=TOP, bias=D),
        B((0, 1.92, 1.14), (0.36, 0.34, 0.04), PATCH, DC, keep=FRONT, bias=D),
        B((0, 1.57, 1.08), (0.5, 0.36, 0.34), (CREAM, CREAM, CREAM_D), DC, (CREAM_D,) * 3, 0.1, 14, bias=D, keep=(0, 1, 2, 4)),
        B((0, 1.66, 1.26), (0.18, 0.12, 0.06), NAVY, DC, keep=FRONT, bias=D * 2),
    ]
    head += eyes(1.88, 1.14, 0.28, white=WHITE, size=(0.13, 0.18))
    for s in (-1, 1):
        head += [
            B((s * 0.28, 2.0, 1.15), (0.26, 0.05, 0.04), NAVY, DC, keep=FRONT, bias=D * 2),
            B((s * 0.22, 2.95, 0.55), (0.14, 1.1, 0.14), NAVY, 0.14, seed=21 + s),
            B((s * 0.27, 3.6, 0.5), (0.12, 0.25, 0.12), NAVY, 0.12, seed=25 + s),
            B((s * 0.34, 2.4, 0.55), (0.1, 0.45, 0.1), NAVY, 0.12, seed=30 + s),
        ]
    g["head"] = FaceSet.concat(head)
    for s, nm in ((-1, "earL"), (1, "earR")):
        g[nm] = FaceSet.concat([
            B((s * 0.62, 2.04, 0.58), (0.44, 0.14, 0.32), (ORANGE, ORANGE, ORANGE_D), 0.1),
            B((s * 0.64, 2.04, 0.64), (0.32, 0.16, 0.18), (CREAM, CREAM, CREAM_D), 0.1, keep=(2, 4), bias=D),
        ])
    piv = {"head": (0, 1.2, 0.45), "tail": (0, 1.25, -0.7), "earL": (-0.45, 2.04, 0.58), "earR": (0.45, 2.04, 0.58)}
    for i, (lx, lz) in enumerate([(-0.28, 0.35), (0.28, 0.35), (-0.28, -0.5), (0.28, -0.5)]):
        g[f"leg{i}"] = FaceSet.concat([
            B((lx, 0.5, lz), (0.27, 0.42, 0.27), (CREAM, CREAM, CREAM_D), DC + 0.04, (CREAM_D,) * 3, 0.12, 50 + i),
            B((lx, 0.25, lz), (0.23, 0.22, 0.23), (STONE_L, STONE_L, STONE_D), DC + 0.04),
            B((lx, 0.07, lz + 0.02), (0.28, 0.14, 0.32), NAVY, DC + 0.04),
        ])
        piv[f"leg{i}"] = (lx, 0.72, lz)
    return Character("Deer", "Gentle forest runner", g, piv, 0.75, 0.45, 1.5)


# --------------------------------------------------------------------------- fox
def make_fox():
    g = {}
    W3 = (WHITE, WHITE, CREAM_D)
    g["body"] = FaceSet.concat([
        B((0, 0.95, -0.1), (0.78, 0.66, 1.1), ORANGE, CELL, ORANGE_D, 0.15, 1),
        B((0, 0.66, -0.1), (0.8, 0.2, 1.0), W3, CELL, keep=(0, 1, 3), bias=D),
        B((0, 0.95, 0.5), (0.62, 0.55, 0.1), W3, DC, keep=FRONT, bias=D),
        B((0, 1.2, 0.42), (0.46, 0.42, 0.4), ORANGE, CELL, ORANGE_D, 0.15, 3),
    ])
    g["tail"] = FaceSet.concat([
        B((0, 1.05, -0.95), (0.36, 0.36, 0.7), ORANGE, DC + 0.04, ORANGE_D, 0.2, 4),
        B((0, 1.08, -1.4), (0.4, 0.4, 0.3), W3, DC + 0.04),
        B((0, 1.12, -1.05), (0.28, 0.28, 0.25), ORANGE_D, DC + 0.04, keep=(2,)),
    ])
    head = [
        B((0, 1.55, 0.72), (0.72, 0.56, 0.62), ORANGE, CELL, ORANGE_D, 0.12, 11),
        B((0, 1.42, 1.12), (0.34, 0.28, 0.36), W3, DC, bias=D, keep=(0, 1, 2, 4)),
        B((0, 1.49, 1.3), (0.13, 0.1, 0.06), BLACK, DC, keep=FRONT, bias=D * 2),
        B((-0.37, 1.45, 0.8), (0.06, 0.3, 0.34), W3, DC, keep=LEFT, bias=D),
        B((0.37, 1.45, 0.8), (0.06, 0.3, 0.34), W3, DC, keep=RIGHT, bias=D),
        B((0, 1.84, 0.9), (0.26, 0.04, 0.26), ORANGE_D, DC, keep=TOP, bias=D),
    ]
    head += eyes(1.62, 1.04, 0.21, size=(0.14, 0.1), white=None)
    for s in (-1, 1):
        head.append(B((s * 0.23, 1.72, 1.04), (0.2, 0.04, 0.04), BLACK, DC, keep=FRONT, bias=D * 2))
    g["head"] = FaceSet.concat(head)
    for s, nm in ((-1, "earL"), (1, "earR")):
        g[nm] = FaceSet.concat([
            B((s * 0.24, 2.0, 0.6), (0.22, 0.34, 0.12), ORANGE, DC),
            B((s * 0.24, 2.27, 0.6), (0.14, 0.24, 0.1), NAVY, DC),
            B((s * 0.24, 1.98, 0.67), (0.11, 0.22, 0.03), CREAM, DC, keep=FRONT, bias=D),
        ])
    piv = {"head": (0, 1.2, 0.45), "tail": (0, 1.0, -0.6), "earL": (-0.24, 1.9, 0.6), "earR": (0.24, 1.9, 0.6)}
    for i, (lx, lz) in enumerate([(-0.25, 0.38), (0.25, 0.38), (-0.25, -0.5), (0.25, -0.5)]):
        g[f"leg{i}"] = FaceSet.concat([
            B((lx, 0.52, lz), (0.2, 0.34, 0.2), ORANGE, DC + 0.04, ORANGE_D, 0.15, 60 + i),
            B((lx, 0.22, lz), (0.19, 0.3, 0.19), NAVY, DC + 0.04),
            B((lx, 0.05, lz + 0.03), (0.22, 0.1, 0.26), BLACK, DC + 0.04),
        ])
        piv[f"leg{i}"] = (lx, 0.7, lz)
    return Character("Fox", "Quick and clever", g, piv, 0.85, 0.42, 1.2, tail_amp=1.3)


# --------------------------------------------------------------------------- bunny
def make_bunny():
    g = {}
    W3 = (WHITE, WHITE, CREAM_D)
    g["body"] = FaceSet.concat([
        B((0, 0.82, 0.0), (0.9, 0.78, 0.9), W3, CELL, (CREAM,) * 3, 0.15, 1),
        B((0, 0.7, 0.42), (0.55, 0.5, 0.05), (CREAM, CREAM, CREAM_D), DC, keep=FRONT, bias=D),
    ])
    g["tail"] = FaceSet.concat([B((0, 0.85, -0.55), (0.3, 0.3, 0.26), W3, 0.1), B((0, 0.85, -0.58), (0.2, 0.2, 0.2), CREAM, 0.1, keep=(2, 5))])
    head = [B((0, 1.5, 0.3), (0.85, 0.72, 0.7), W3, CELL, (CREAM,) * 3, 0.1, 5)]
    head += eyes(1.58, 0.66, 0.22, size=(0.12, 0.18))
    head += [
        B((0, 1.43, 0.66), (0.12, 0.09, 0.05), BLOS_L, DC, keep=FRONT, bias=D * 2),
        B((0, 1.33, 0.66), (0.14, 0.04, 0.04), BLOS_D, DC, keep=FRONT, bias=D * 2),
        B((-0.34, 1.4, 0.66), (0.14, 0.1, 0.03), BLOS_W, DC, keep=FRONT, bias=D),
        B((0.34, 1.4, 0.66), (0.14, 0.1, 0.03), BLOS_W, DC, keep=FRONT, bias=D),
    ]
    g["head"] = FaceSet.concat(head)
    for s, nm in ((-1, "earL"), (1, "earR")):
        g[nm] = FaceSet.concat([
            B((s * 0.22, 2.3, 0.2), (0.22, 0.95, 0.1), W3, DC + 0.04, (CREAM,) * 3, 0.1, 7),
            B((s * 0.22, 2.3, 0.26), (0.12, 0.78, 0.03), BLOS_L, DC, keep=FRONT, bias=D),
        ])
    piv = {"head": (0, 1.1, 0.2), "tail": (0, 0.85, -0.5), "earL": (-0.22, 1.85, 0.2), "earR": (0.22, 1.85, 0.2)}
    for i, (lx, lz, big) in enumerate([(-0.27, 0.3, 0), (0.27, 0.3, 0), (-0.32, -0.3, 1), (0.32, -0.3, 1)]):
        w = 0.3 if big else 0.22
        g[f"leg{i}"] = FaceSet.concat([
            B((lx, 0.3, lz), (w, 0.5, w + 0.08), W3, DC + 0.04, (CREAM,) * 3, 0.1, 80 + i),
            B((lx, 0.06, lz + 0.08), (w + 0.02, 0.12, w + 0.3 if big else w + 0.1), (CREAM, CREAM, CREAM_D), DC + 0.04),
        ])
        piv[f"leg{i}"] = (lx, 0.55, lz)
    return Character("Bunny", "Bouncy and bright", g, piv, 0.85, 0.42, 1.55)


# --------------------------------------------------------------------------- penguin
def make_penguin():
    g = {}
    g["body"] = FaceSet.concat([
        B((0, 0.95, 0), (0.96, 1.15, 0.78), NAVY, CELL, (BLACK,) * 3, 0.1, 1),
        B((0, 0.88, 0.4), (0.7, 0.9, 0.05), (WHITE, WHITE, CREAM_D), DC, keep=FRONT, bias=D),
        B((0, 1.5, 0), (1.0, 0.18, 0.82), (ACCENT, ACCENT, BLOS_D), DC),
        B((0.32, 1.2, 0.4), (0.16, 0.55, 0.06), (ACCENT, ACCENT, BLOS_D), DC, keep=FRONT, bias=D),
    ])
    head = [
        B((0, 1.95, 0), (0.88, 0.72, 0.78), NAVY, CELL, (BLACK,) * 3, 0.1, 3),
        B((0, 1.9, 0.4), (0.62, 0.42, 0.05), (WHITE, WHITE, CREAM_D), DC, keep=FRONT, bias=D),
        B((0, 1.8, 0.5), (0.26, 0.13, 0.22), ORANGE, DC, bias=D),
    ]
    head += eyes(2.0, 0.44, 0.18, size=(0.13, 0.17), white=WHITE)
    g["head"] = FaceSet.concat(head)
    g["tail"] = FaceSet.concat([B((0, 0.55, -0.5), (0.3, 0.15, 0.22), NAVY, 0.1)])
    piv = {"head": (0, 1.55, 0), "tail": (0, 0.6, -0.4), "biped": True}
    for i, sx in ((0, -0.26), (1, 0.26)):
        g[f"leg{i}"] = FaceSet.concat([B((sx, 0.12, 0.12), (0.32, 0.2, 0.52), ORANGE, DC + 0.04)])
        piv[f"leg{i}"] = (sx, 0.3, 0)
    for i, sx in ((2, -1), (3, 1)):
        g[f"leg{i}"] = FaceSet.concat([B((sx * 0.58, 1.05, 0), (0.12, 0.8, 0.4), NAVY, DC + 0.04, (BLACK,) * 3, 0.1, 9 + i)])
        piv[f"leg{i}"] = (sx * 0.55, 1.4, 0)
    return Character("Penguin", "Waddles with style", g, piv, 0.9, 0.45, 1.5, legamp=0.7)


# --------------------------------------------------------------------------- robot
def make_robot():
    g = {}
    S3 = (STONE_L, STONE_L, STONE_D)
    g["body"] = FaceSet.concat([
        B((0, 1.15, 0), (1.0, 0.95, 0.8), S3, CELL, (CREAM_D, CREAM_D, STONE_D), 0.1, 1),
        B((0, 1.2, 0.42), (0.58, 0.42, 0.04), BLACK, DC, keep=FRONT, bias=D),
        B((0, 1.2, 0.45), (0.46, 0.3, 0.03), WATER_L, DC, keep=FRONT, bias=D * 2),
        B((-0.18, 0.88, 0.42), (0.1, 0.1, 0.04), ACCENT, DC, keep=FRONT, bias=D),
        B((0.0, 0.88, 0.42), (0.1, 0.1, 0.04), GOLD, DC, keep=FRONT, bias=D),
        B((0.18, 0.88, 0.42), (0.1, 0.1, 0.04), GRASS_L, DC, keep=FRONT, bias=D),
        B((0, 1.2, -0.52), (0.62, 0.72, 0.28), NAVY, DC + 0.04),
        B((0, 0.7, 0), (1.04, 0.1, 0.84), (ACCENT, ACCENT, BLOS_D), DC),
    ])
    head = [
        B((0, 2.0, 0), (0.88, 0.72, 0.74), S3, CELL, (CREAM_D, CREAM_D, STONE_D), 0.1, 3),
        B((0, 2.0, 0.38), (0.7, 0.36, 0.04), BLACK, DC, keep=FRONT, bias=D),
        B((0, 2.62, 0), (0.06, 0.45, 0.06), STONE_D, 0.1),
        B((0, 2.92, 0), (0.16, 0.16, 0.16), ACCENT, 0.08),
    ]
    for s in (-1, 1):
        head.append(B((s * 0.2, 2.0, 0.4), (0.17, 0.15, 0.03), WATER_L, DC, keep=FRONT, bias=D * 2))
        head.append(B((s * 0.47, 2.0, 0), (0.08, 0.22, 0.22), STONE_D, DC, keep=RIGHT if s > 0 else LEFT, bias=D))
    g["head"] = FaceSet.concat(head)
    piv = {"head": (0, 1.65, 0), "biped": True, "tail": (0, 1, 0)}
    for i, sx in ((0, -0.28), (1, 0.28)):
        g[f"leg{i}"] = FaceSet.concat([
            B((sx, 0.4, 0), (0.3, 0.62, 0.3), (STONE_D, STONE_D, NAVY), DC + 0.04),
            B((sx, 0.08, 0.1), (0.36, 0.16, 0.52), NAVY, DC + 0.04),
        ])
        piv[f"leg{i}"] = (sx, 0.72, 0)
    for i, sx in ((2, -1), (3, 1)):
        g[f"leg{i}"] = FaceSet.concat([
            B((sx * 0.66, 1.15, 0), (0.22, 0.7, 0.24), (STONE_D, STONE_D, NAVY), DC + 0.04),
            B((sx * 0.66, 0.74, 0.03), (0.26, 0.2, 0.28), ACCENT, DC + 0.04),
        ])
        piv[f"leg{i}"] = (sx * 0.6, 1.5, 0)
    return Character("Robot", "Beep boop, bounce", g, piv, 0.85, 0.45, 1.8, legamp=0.8)


# --------------------------------------------------------------------------- bean (Fall Guys style)
def make_bean(name="Bean", blurb="Born to tumble", lit=ACCENT, dark=BLOS_D, top=BLOS_L, band=WHITE, shoes=NAVY):
    """A jellybean racer: capsule body, big eyes on the FRONT only, stubby arms, chunky shoes."""
    g = {}
    BODY = (top, lit, dark)
    g["body"] = FaceSet.concat([
        B((0, 1.05, 0), (0.92, 1.0, 0.74), BODY, CELL, (lit, lit, dark), 0.1, 1),
        B((0, 0.5, 0), (0.78, 0.3, 0.62), BODY, CELL, (lit, lit, dark), 0.1, 2),
        B((0, 1.02, 0), (0.98, 0.16, 0.8), (band, band, CREAM_D), DC),
    ])
    head = [
        B((0, 1.72, 0), (0.86, 0.5, 0.7), BODY, CELL, (lit, lit, dark), 0.1, 3),
        B((0, 2.04, 0), (0.62, 0.16, 0.5), BODY, CELL, (lit, lit, dark), 0.1, 4),
    ]
    for s in (-1, 1):
        head.append(B((s * 0.2, 1.8, 0.35), (0.26, 0.34, 0.04), WHITE, DC, keep=FRONT, bias=D))
        head.append(B((s * 0.2 + s * 0.02, 1.78, 0.37), (0.12, 0.2, 0.04), BLACK, DC, keep=FRONT, bias=D * 2))
        head.append(B((s * 0.2 - s * 0.01, 1.85, 0.4), (0.05, 0.06, 0.03), WHITE, 0.04, keep=FRONT, bias=D * 3))
    head.append(B((0, 1.56, 0.36), (0.2, 0.05, 0.03), dark, DC, keep=FRONT, bias=D))   # tiny smile
    g["head"] = FaceSet.concat(head)
    piv = {"head": (0, 1.5, 0), "biped": True}
    for i, sx in ((0, -0.24), (1, 0.24)):
        g[f"leg{i}"] = FaceSet.concat([
            B((sx, 0.38, 0), (0.3, 0.36, 0.32), BODY, DC + 0.04),
            B((sx, 0.1, 0.07), (0.34, 0.22, 0.5), (shoes, shoes, BLACK), DC + 0.04),
        ])
        piv[f"leg{i}"] = (sx, 0.6, 0)
    for i, sx in ((2, -1), (3, 1)):
        g[f"leg{i}"] = FaceSet.concat([
            B((sx * 0.58, 1.18, 0), (0.2, 0.6, 0.22), BODY, DC + 0.04),
            B((sx * 0.58, 0.82, 0.02), (0.24, 0.2, 0.26), (band, band, CREAM_D), DC + 0.04),
        ])
        piv[f"leg{i}"] = (sx * 0.56, 1.45, 0)
    ch = Character(name, blurb, g, piv, 0.85, 0.42, 1.9, legamp=0.9)
    ch.tint = lit
    return ch


# name, blurb, lit, dark, top, band, shoes
BEAN_SKINS = [
    ("Pip", "Hot pink, hot headed", ACCENT, BLOS_D, BLOS_L, WHITE, NAVY),
    ("Mochi", "Cool blue sprinter", WATER, WATER_D, WATER_L, WHITE, NAVY),
    ("Waffle", "Golden and gutsy", GOLD, GOLD_D, SUN0, CREAM, NAVY),
    ("Mint", "Fresh and fearless", GRASS_L, GRASS_M, CREAM, WHITE, NAVY),
    ("Nugget", "Orange you glad", ORANGE, ORANGE_D, SUN2, CREAM, NAVY),
    ("Plum", "Sleepy but speedy", BLOS_D, M_FAR, BLOS_L, CREAM, BLACK),
]


def make_beans():
    return [make_bean(*s) for s in BEAN_SKINS]


def make_all():
    return [make_bean(*BEAN_SKINS[0]), make_deer(), make_fox(), make_bunny(), make_penguin(), make_robot()]
