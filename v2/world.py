"""Level geometry: islands, trees, cabin, bridge, fences, lanterns, waterfall, decals."""
import math
import random
import numpy as np
from engine import *
from fx import K_GRASS, K_FLOWER, K_GLOW, K_STREAK, K_RIPPLE, K_MIST

# (x0, y0, z0, x1, y1, z1); y1 is the walkable top
PLATFORMS = [
    (-5, -6, -5, 5, 0, 5),
    (-1, -6, 8, 3, 1.5, 12),
    (4, -6, 9, 8, 3, 14),
    (9, -6, 11, 13, 4.5, 15),
    (10, -6, 18, 14, 6, 22),
    (5, -6, 23, 9, 7.5, 27),
    (-1, -6, 24, 3, 7.5, 28),
    (-6, -6, 28, -2, 9, 32),
]
CAP = 0.3

DIRT3 = (DIRT_L, DIRT_M, DIRT_D)
DIRT_ALT = (DIRT_M, DIRT_D, DIRT_X)
GRASS3 = (GRASS_L, GRASS_M, GRASS_D)
GRASS_ALT = (GRASS_M, GRASS_D, GRASS_D)
WOOD3 = (WOOD_L, WOOD_L, WOOD_D)
STONE3 = (STONE_L, STONE_L, STONE_D)
LEAF3 = (GRASS_M, LEAF_L, LEAF_D)
LEAF_ALT = (GRASS_L, GRASS_M, LEAF_D)
BLOS3 = (BLOS_W, BLOS_L, BLOS_D)
BLOS_ALT = (BLOS_L, BLOS_D, BLOS_D)
WATER3 = (WATER_L, WATER, WATER_D)
LAMP3 = (LAMP, LAMP, GOLD)


def island(b, seed):
    x0, y0, z0, x1, y1, z1 = b
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    w, d = x1 - x0, z1 - z0
    parts = [
        box((cx, (y0 + y1 - CAP) / 2, cz), (w, y1 - CAP - y0, d), DIRT3, 1.0, DIRT_ALT, 0.22, seed),
        box((cx, y1 - CAP / 2, cz), (w + 0.2, CAP, d + 0.2), GRASS3, 1.0, GRASS_ALT, 0.25, seed + 1),
        # stalactite tiers under the island
        box((cx, y0 - 1.0, cz), (w - 1.5, 2.0, d - 1.5), DIRT3, 1.0, DIRT_ALT, 0.2, seed + 2),
        box((cx, y0 - 2.5, cz), (w - 3.0 if w > 4 else 1.0, 1.5, d - 3.0 if d > 4 else 1.0), DIRT3, 1.0, DIRT_ALT, 0.2, seed + 3),
    ]
    return parts


def fence(x0, z0, x1, z1, y):
    """Posts + two rails along a line (axis-aligned)."""
    parts = []
    n = max(1, int(math.hypot(x1 - x0, z1 - z0) / 1.3))
    for i in range(n + 1):
        t = i / n
        x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        parts.append(box((x, y + 0.45, z), (0.16, 0.9, 0.16), WOOD3, 0.5, None, 0, 1))
    mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
    lx, lz = max(abs(x1 - x0), 0.1), max(abs(z1 - z0), 0.1)
    sx = lx if abs(x1 - x0) > 0 else 0.07
    sz = lz if abs(z1 - z0) > 0 else 0.07
    for hy in (0.35, 0.7):
        parts.append(box((mx, y + hy, mz), (sx, 0.09, sz), WOOD3, 1.5, None, 0, 2))
    return parts


def tree(x, y, z, kind, seed):
    parts = [box((x, y + 1.1, z), (0.5, 2.2, 0.5), (WOOD_L, WOOD_L, WOOD_D), 0.8, None, 0, seed)]
    cols, alt = (BLOS3, BLOS_ALT) if kind == "blossom" else (LEAF3, LEAF_ALT)
    parts += [
        box((x, y + 2.7, z), (2.6, 1.2, 2.6), cols, 0.9, alt, 0.3, seed + 1),
        box((x, y + 3.6, z), (2.0, 1.0, 2.0), cols, 0.9, alt, 0.3, seed + 2),
        box((x, y + 4.3, z), (1.2, 0.7, 1.2), cols, 0.9, alt, 0.3, seed + 3),
    ]
    return parts


def lantern(x, y, z):
    return [
        box((x, y + 0.9, z), (0.12, 1.8, 0.12), WOOD3, 0.9, None, 0, 1),
        box((x, y + 1.95, z), (0.4, 0.4, 0.4), LAMP3, 0.4, None, 0, 2),
        box((x, y + 2.25, z), (0.5, 0.1, 0.5), (WOOD_D, WOOD_D, WOOD_D), 0.5, None, 0, 3),
    ]


def cabin(cx, y, cz):
    w, h, d = 3.0, 2.0, 2.6
    parts = [
        box((cx, y + h / 2, cz), (w, h, d), (CREAM, CREAM, CREAM_D), 0.8, (CREAM_D,) * 3, 0.1, 5),
        box((cx, y + h + 0.3, cz), (w + 0.5, 0.6, d + 0.5), (ACCENT, ACCENT, BLOS_D), 0.8, (BLOS_D,) * 3, 0.2, 6),
        box((cx, y + h + 0.85, cz), (w - 0.5, 0.6, d - 0.3), (ACCENT, ACCENT, BLOS_D), 0.8, (BLOS_D,) * 3, 0.2, 7),
        box((cx, y + h + 1.35, cz), (w - 1.5, 0.5, d - 1.2), (ACCENT, ACCENT, BLOS_D), 0.8, (BLOS_D,) * 3, 0.2, 8),
        box((cx + 1.0, y + h + 1.8, cz), (0.35, 0.9, 0.35), STONE3, 0.5, None, 0, 9),  # chimney
        box((cx - 0.5, y + 0.7, cz - d / 2 - 0.03), (0.8, 1.4, 0.08), WOOD3, 0.6, None, 0, 10),  # door
        box((cx - 0.3, y + 0.65, cz - d / 2 - 0.08), (0.08, 0.08, 0.06), (GOLD, GOLD, GOLD_D), 0.2),  # handle
        box((cx + 0.7, y + 1.2, cz - d / 2 - 0.03), (0.6, 0.6, 0.08), LAMP3, 0.3, None, 0, 11),  # glowing window
        box((cx + 0.7, y + 1.2, cz - d / 2 - 0.08), (0.7, 0.08, 0.06), WOOD3, 0.5),
        box((cx + 0.7, y + 0.88, cz - d / 2 - 0.08), (0.7, 0.08, 0.06), WOOD3, 0.5),
        box((cx - 0.5, y + 0.05, cz - d / 2 - 0.4), (1.1, 0.1, 0.6), STONE3, 0.5),  # doorstep
    ]
    solid = (cx - w / 2, y, cz - d / 2, cx + w / 2, y + h, cz + d / 2)
    return parts, solid


class Level:
    def __init__(self):
        rng = random.Random(21)
        parts = []
        self.solids = [tuple(map(float, b)) for b in PLATFORMS]
        for i, b in enumerate(PLATFORMS):
            parts += island(b, 100 + i * 7)
        # stepping stone between island 0 and 1
        st = (-0.6, -3, 5.9, 0.6, 0.6, 7.1)
        parts += island(st, 300)
        self.solids.append(st)
        # cabin on the start island
        cab, csolid = cabin(-2.6, 0, 3.0)
        parts += cab
        self.solids.append(csolid)
        # fences along the front of start island and island 3
        parts += fence(-5, -4.6, 5, -4.6, 0)
        parts += fence(9.2, 11.4, 12.8, 11.4, 4.5)
        parts += fence(5, 23.4, 9, 23.4, 7.5)
        # trees
        parts += tree(3.5, 0, -2.5, "blossom", 400)
        parts += tree(7, 3, 12.6, "blossom", 410)
        parts += tree(13, 6, 21, "leaf", 420)
        parts += tree(8.4, 7.5, 26.2, "blossom", 430)
        parts += tree(-4.6, 9, 31.2, "leaf", 440)
        for tx, ty, tz in ((3.5, 0, -2.5), (7, 3, 12.6), (13, 6, 21), (8.4, 7.5, 26.2), (-4.6, 9, 31.2)):
            self.solids.append((tx - 0.25, ty, tz - 0.25, tx + 0.25, ty + 2.2, tz + 0.25))
        # bushes + rocks + mushrooms
        for (bx, by, bz) in ((-4.2, 0, 0.5), (4.2, 0, 3.5), (0.8, 1.5, 11.0), (12.2, 4.5, 14.0), (10.5, 6, 21.2), (-0.2, 7.5, 27.2)):
            parts.append(box((bx, by + 0.35, bz), (1.1, 0.7, 1.0), LEAF3, 0.55, LEAF_ALT, 0.3, int(bx * 10) % 97))
            parts.append(box((bx + 0.2, by + 0.75, bz), (0.7, 0.3, 0.7), LEAF3, 0.55, LEAF_ALT, 0.3, 5))
        for i in range(14):
            b = PLATFORMS[i % len(PLATFORMS)]
            rx, rz = rng.uniform(b[0] + 0.5, b[3] - 0.5), rng.uniform(b[2] + 0.5, b[5] - 0.5)
            if b is PLATFORMS[0] and rx < -0.5 and rz > 1:
                continue
            s = rng.uniform(0.3, 0.6)
            parts.append(box((rx, b[4] + s * 0.3, rz), (s, s * 0.6, s * 0.8), STONE3, 0.6, (STONE_D,) * 3, 0.3, i))
        for (mx, my, mz) in ((2.2, 0, 2.5), (6.2, 3, 12.2), (11, 4.5, 14.3), (-0.4, 7.5, 25)):
            parts.append(box((mx, my + 0.2, mz), (0.14, 0.4, 0.14), (CREAM, CREAM, CREAM_D), 0.3))
            parts.append(box((mx, my + 0.46, mz), (0.5, 0.2, 0.5), (ACCENT, ACCENT, BLOS_D), 0.25, (WHITE,) * 3, 0.1, 3))
        # lanterns
        self.lanterns = [(4.4, 0, -4.2), (-4.4, 0, -4.2), (12.4, 4.5, 11.8), (10.5, 6, 18.6), (-5.4 + 0.8, 9, 28.8)]
        for l in self.lanterns:
            parts += lantern(*l)
        # bridge between islands 5 and 6 (visual planks + one solid slab)
        by = 7.5 - 0.15
        for i in range(10):
            parts.append(box((3.1 + i * 0.2, by, 25.6), (0.17, 0.12, 1.5), WOOD3, 0.8, ((WOOD_D),) * 3, 0.3, i))
        for rz in (24.8, 26.4):
            parts.append(box((4, by + 0.55, rz), (2.1, 0.08, 0.08), WOOD3, 1.5))
            for px in (3.1, 4.0, 4.9):
                parts.append(box((px, by + 0.3, rz), (0.1, 0.6, 0.1), WOOD3, 0.5))
        self.solids.append((2.9, 7.2, 24.8, 5.1, 7.5, 26.4))
        # waterfall off the front (-z) of island 4 + pond on top
        parts.append(box((12, 0.0, 17.94), (1.0, 12.0, 0.1), WATER3, 1.0, (WATER_L,) * 3, 0.35, 9))
        parts.append(box((12, 6.02, 19.2), (2.4, 0.04, 2.0), WATER3, 0.8, (WATER_L,) * 3, 0.3, 4, 0.0))
        for dx in (-1.3, 1.3):
            parts.append(box((12 + dx, 6.1, 19.2), (0.3, 0.2, 2.0), STONE3, 0.5, (STONE_D,) * 3, 0.4, 8))
        self.static = FaceSet.concat(parts)
        # decals: grass blades and flowers on island tops
        dec = []
        for b in PLATFORMS + [st]:
            area = (b[3] - b[0]) * (b[5] - b[2])
            for _ in range(int(area * 2.2)):
                dec.append((rng.uniform(b[0] + 0.3, b[3] - 0.3), b[4] + 0.01, rng.uniform(b[2] + 0.3, b[5] - 0.3), -0.2, K_GRASS, rng.randint(0, 3)))
            for _ in range(int(area * 0.35)):
                dec.append((rng.uniform(b[0] + 0.5, b[3] - 0.5), b[4] + 0.05, rng.uniform(b[2] + 0.5, b[5] - 0.5), -0.2, K_FLOWER, rng.randint(0, 2)))
        for l in self.lanterns:
            dec.append((l[0], l[1] + 1.95, l[2], 0.5, K_GLOW, rng.random() * 6))
        dec.append((-2.6 + 0.7, 1.2, 3.0 - 1.3 - 0.1, 0.5, K_GLOW, 1.0))
        # waterfall streaks
        for i in range(10):
            dec.append((12 + rng.uniform(-0.4, 0.4), 6 - i * 0.9, 17.8, -0.1, K_STREAK, rng.random()))
        for i in range(3):
            dec.append((12 + (i - 1) * 0.5, 6.05, 19.2 + (i - 1) * 0.3, -0.2, K_RIPPLE, i * 2.0))
        dec.append((12, -5.5, 17.5, 0.0, K_MIST, 0.0))
        dec.append((12, -3.5, 17.5, 0.0, K_MIST, 1.0))
        self.decals = np.array(dec, float)
        # clouds drifting between islands (world-space puffs)
        # coins
        self.coins = []
        for pi in range(7):
            b = PLATFORMS[pi]
            mx, mz = (b[0] + b[3]) / 2, (b[2] + b[5]) / 2
            w = (b[3] - b[0]) * 0.28
            for k in (-1, 0, 1):
                self.coins.append([mx + k * w, b[4] + 1.0 + (0.6 if k == 0 else 0.0), mz + (0.8 if pi == 0 else 0), False])
        # checkpoint on island 3, goal flag on island 7
        c = PLATFORMS[3]
        self.checkpoint = ((c[0] + c[3]) / 2 + 0.8, c[4], (c[2] + c[5]) / 2 - 0.5)
        g = PLATFORMS[-1]
        self.goal = ((g[0] + g[3]) / 2, g[4], (g[2] + g[5]) / 2)
        pole = [
            box((self.goal[0], self.goal[1] + 1.8, self.goal[2]), (0.14, 3.6, 0.14), WOOD3, 0.9),
            box((self.goal[0], self.goal[1] + 3.7, self.goal[2]), (0.3, 0.3, 0.3), (GOLD, GOLD, GOLD_D), 0.3),
            box((self.goal[0], self.goal[1] + 0.15, self.goal[2]), (0.8, 0.3, 0.8), STONE3, 0.5),
        ]
        cp = self.checkpoint
        pole += [box((cp[0], cp[1] + 1.1, cp[2]), (0.1, 2.2, 0.1), WOOD3, 0.9),
                 box((cp[0], cp[1] + 0.1, cp[2]), (0.6, 0.2, 0.6), STONE3, 0.5)]
        self.static = FaceSet.concat([self.static] + pole)

    def flag_cloth(self, base, top, t, col, col2, length=1.5, h=0.8):
        """Animated waving cloth: vertical strips with a sine ripple."""
        n = 6
        out = []
        for i in range(n):
            x0, x1 = length * i / n, length * (i + 1) / n
            w0 = math.sin(t * 0.18 - i * 0.9) * 0.14 * (i / n + 0.2)
            w1 = math.sin(t * 0.18 - (i + 1) * 0.9) * 0.14 * ((i + 1) / n + 0.2)
            bx, by, bz = base[0], top, base[2]
            q = [(bx + x0, by, bz + w0), (bx + x1, by, bz + w1), (bx + x1, by - h, bz + w1), (bx + x0, by - h, bz + w0)]
            c = col if i % 2 == 0 else col2
            f = quad_face(q, c)
            out += [f, FaceSet(f.Q[:, ::-1], f.C, -f.N, f.CS, f.CF, f.B)]
        return FaceSet.concat(out)
