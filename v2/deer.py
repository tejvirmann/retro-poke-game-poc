"""Rigged voxel-ish deer built from numpy box groups."""
import math
import numpy as np
from engine import *

CELL = 0.3


def _fur(c, size, seed, cols=None, alt=None, p=0.2, bias=0.0):
    cols = cols or (ORANGE, ORANGE, ORANGE_D)
    alt = alt or (ORANGE_D, ORANGE_D, ORANGE_D)
    return box(c, size, cols, CELL, alt, p, seed, bias)


FUR_ALT = (ORANGE_D, ORANGE_D, DIRT_D)
CREAM3 = (CREAM, CREAM, CREAM_D)
PATCH = (DIRT_M, DIRT_M, DIRT_D)
DARK3 = (NAVY, NAVY, NAVY)
EYE3 = (BLACK, BLACK, BLACK)
WHITE3 = (WHITE, WHITE, CREAM_D)
SOCK = (STONE_L, STONE_L, STONE_D)
D = -0.4  # detail bias


def _build():
    g = {}
    g["body"] = FaceSet.concat([
        box((0, 1.0, -0.1), (0.9, 0.8, 1.15), (ORANGE, ORANGE, ORANGE_D), CELL, FUR_ALT, 0.18, 1),
        box((0, 0.68, -0.1), (0.92, 0.26, 1.0), CREAM3, CELL, (CREAM_D,) * 3, 0.15, 2, D),
        box((0, 1.0, 0.5), (0.86, 0.62, 0.18), CREAM3, CELL, (CREAM_D,) * 3, 0.15, 3, D),
        box((-0.47, 1.12, -0.25), (0.06, 0.34, 0.55), PATCH, CELL, None, 0, 4, D),
        box((0.47, 1.12, -0.25), (0.06, 0.34, 0.55), PATCH, CELL, None, 0, 5, D),
        box((0, 1.42, -0.1), (0.6, 0.06, 0.8), PATCH, CELL, None, 0, 6, D),  # back saddle stripe
        box((0, 1.3, 0.45), (0.5, 0.62, 0.5), (ORANGE, ORANGE, ORANGE_D), CELL, FUR_ALT, 0.2, 7),  # neck
        box((0, 1.2, 0.72), (0.42, 0.4, 0.06), CREAM3, CELL, None, 0, 8, D),  # throat
    ])
    g["tail"] = FaceSet.concat([
        box((0, 1.2, -0.78), (0.2, 0.34, 0.18), CREAM3, 0.2, None, 0, 9),
        box((0, 1.04, -0.8), (0.16, 0.1, 0.16), DARK3, 0.2, None, 0, 10, D),
    ])
    head = [
        box((0, 1.82, 0.78), (0.82, 0.72, 0.72), (ORANGE, ORANGE, ORANGE_D), CELL, FUR_ALT, 0.15, 11),
        box((0, 2.18, 0.9), (0.38, 0.05, 0.3), PATCH, 0.15, None, 0, 12, D),
        box((0, 1.92, 1.14), (0.36, 0.34, 0.04), PATCH, 0.15, None, 0, 13, D),
        box((0, 1.57, 1.08), (0.5, 0.36, 0.34), CREAM3, CELL, (CREAM_D,) * 3, 0.12, 14, D),
        box((0, 1.66, 1.26), (0.18, 0.12, 0.06), DARK3, 0.12, None, 0, 15, D * 2),
        box((0, 1.5, 1.26), (0.26, 0.04, 0.05), PATCH, 0.12, None, 0, 16, D * 2),
    ]
    for s in (-1, 1):
        head += [
            box((s * 0.28, 1.88, 1.14), (0.22, 0.24, 0.05), WHITE3, 0.12, None, 0, 17, D * 2),
            box((s * 0.27, 1.86, 1.18), (0.13, 0.18, 0.05), EYE3, 0.12, None, 0, 18, D * 3),
            box((s * 0.29, 1.91, 1.2), (0.05, 0.05, 0.05), WHITE3, 0.05, None, 0, 19, D * 4),  # eye glint
            box((s * 0.28, 2.0, 1.15), (0.26, 0.05, 0.04), DARK3, 0.1, None, 0, 20, D * 2),  # brow
            box((s * 0.22, 2.95, 0.55), (0.14, 1.1, 0.14), DARK3, 0.3, None, 0, 21 + s),  # horns
            box((s * 0.27, 3.6, 0.5), (0.12, 0.25, 0.12), DARK3, 0.3, None, 0, 25 + s),  # horn tips
            box((s * 0.34, 2.4, 0.55), (0.1, 0.45, 0.1), DARK3, 0.3, None, 0, 30 + s),  # inner prongs
        ]
    g["head"] = FaceSet.concat(head)
    for s, nm in ((-1, "earL"), (1, "earR")):
        g[nm] = FaceSet.concat([
            box((s * 0.62, 2.04, 0.58), (0.44, 0.14, 0.32), (ORANGE, ORANGE, ORANGE_D), 0.15, None, 0, 40 + s),
            box((s * 0.64, 2.04, 0.64), (0.32, 0.16, 0.18), CREAM3, 0.15, None, 0, 42 + s, D),
        ])
    for i, (lx, lz) in enumerate([(-0.28, 0.35), (0.28, 0.35), (-0.28, -0.5), (0.28, -0.5)]):
        g[f"leg{i}"] = FaceSet.concat([
            box((lx, 0.5, lz), (0.27, 0.42, 0.27), CREAM3, 0.15, (CREAM_D,) * 3, 0.15, 50 + i),
            box((lx, 0.25, lz), (0.23, 0.22, 0.23), SOCK, 0.15, None, 0, 60 + i),
            box((lx, 0.07, lz + 0.02), (0.28, 0.14, 0.32), DARK3, 0.15, None, 0, 70 + i),
        ])
    return g


LEG_PIVOT = [(-0.28, 0.72, 0.35), (0.28, 0.72, 0.35), (-0.28, 0.72, -0.5), (0.28, 0.72, -0.5)]
HEAD_PIVOT = (0, 1.2, 0.45)


class Deer:
    def __init__(self):
        self.g = _build()
        self.blink = 0

    def pose(self, pos, yaw, anim, t, air=0.0, scale=1.0):
        """anim: 'idle'|'walk'|'run'|'eat'|'jump'. air: vertical velocity (for jump pose)."""
        sw, bob, head, ear, tail, lift = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
        legs = [0.0] * 4
        if anim == "idle":
            bob = math.sin(t * 0.08) * 0.015
            head = math.sin(t * 0.04) * 0.05
            ear = math.sin(t * 0.2) * 0.12 * (1 if (t // 90) % 3 == 0 else 0.2)
            tail = math.sin(t * 0.15) * 0.3
        elif anim in ("walk", "run"):
            f = 0.3 if anim == "walk" else 0.62
            a = 0.55 if anim == "walk" else 0.95
            ph = t * f
            legs = [math.sin(ph) * a, -math.sin(ph) * a, -math.sin(ph) * a, math.sin(ph) * a]
            bob = abs(math.sin(ph)) * (0.04 if anim == "walk" else 0.14)
            head = math.sin(ph * 2) * 0.05 - (0.12 if anim == "run" else 0)
            ear = math.sin(ph * 2) * 0.3
            tail = math.sin(ph) * 0.4
        elif anim == "eat":
            head = 1.0 + math.sin(t * 0.3) * 0.1
            bob = 0.0
            ear = math.sin(t * 0.3) * 0.2
            tail = math.sin(t * 0.2) * 0.2
        elif anim == "jump":
            up = air > 0
            legs = [-0.8, -0.8, 0.7, 0.7] if up else [-0.4, -0.4, 0.35, 0.35]
            head = -0.3 if up else 0.15
            ear = -0.7 if not up else 0.3
            tail = 0.5
        R_yaw = rot_y_m(yaw)
        T = np.asarray(pos, float) + np.array([0, bob, 0])

        def put(fs, rx=0.0, pivot=(0, 0, 0)):
            # rotate about pivot in local space, then yaw about origin, then translate
            return fs.moved(rot_x_m(rx), pivot).moved(R_yaw * scale, (0, 0, 0), T)

        parts = [put(self.g["body"]), put(self.g["tail"], tail, (0, 1.25, -0.7)),
                 put(self.g["head"], head, HEAD_PIVOT),
                 put(self.g["earL"], ear + head, HEAD_PIVOT), put(self.g["earR"], -ear + head, HEAD_PIVOT)]
        for i in range(4):
            parts.append(put(self.g[f"leg{i}"], legs[i], LEG_PIVOT[i]))
        return FaceSet.concat(parts)
