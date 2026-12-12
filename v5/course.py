"""Visuals for the race course: islands, spinners, wobble tiles, checkpoints, finish arch."""
import math
import random
import numpy as np
from engine import *
from fx import K_GRASS, K_FLOWER, K_GLOW
from world import tree, lantern, WOOD3, STONE3, GRASS3, DIRT3, DIRT_ALT, GRASS_ALT, CAP
from race import Course

TILE_COLS = [((ACCENT, ACCENT, BLOS_D), (BLOS_L, BLOS_L, ACCENT)),
             ((GOLD, GOLD, GOLD_D), (SUN0, SUN0, GOLD)),
             ((WATER, WATER, WATER_D), (WATER_L, WATER_L, WATER))]


def island(b, seed):
    """Coarser than world.island(): the course is long, so fewer, larger cells keep the frame rate up."""
    x0, y0, z0, x1, y1, z1 = b
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    w, d = x1 - x0, z1 - z0
    return [
        box((cx, (y0 + y1 - CAP) / 2, cz), (w, y1 - CAP - y0, d), DIRT3, 1.6, DIRT_ALT, 0.2, seed),
        box((cx, y1 - CAP / 2, cz), (w + 0.2, CAP, d + 0.2), GRASS3, 0.8, GRASS_ALT, 0.18, seed + 1),
        box((cx, y0 - 1.0, cz), (max(1.0, w - 1.5), 2.0, max(1.0, d - 1.5)), DIRT3, 2.0, DIRT_ALT, 0.2, seed + 2),
    ]


class CourseVisuals:
    def __init__(self, course: Course):
        self.c = course
        rng = random.Random(33)
        parts = []
        for i, b in enumerate(course.platforms):
            parts += island(b, 500 + i * 5)
        # side rails on the long bridge + start pad so it reads as a track
        for (x0, z0, x1, z1, y) in ((-4, 6, -4, 34, 0), (4, 6, 4, 34, 0), (-6, 62, -6, 84, 0), (6, 62, 6, 84, 0),
                                    (-7, 117, -7, 135, 5.2), (7, 117, 7, 135, 5.2)):
            n = int(abs(z1 - z0) / 1.4) + 1
            for k in range(n + 1):
                z = z0 + (z1 - z0) * k / n
                parts.append(box((x0, y + 0.3, z), (0.18, 0.6, 0.18), (ACCENT, ACCENT, BLOS_D), 0.3))
            parts.append(box((x0, y + 0.62, (z0 + z1) / 2), (0.14, 0.12, abs(z1 - z0)), (BLOS_W, BLOS_W, BLOS_L), 2.0))
        # start gate
        for sx in (-6.4, 6.4):
            parts.append(box((sx, 2.2, 6.0), (0.5, 4.4, 0.5), WOOD3, 0.5))
        parts.append(box((0, 4.4, 6.0), (13.4, 0.7, 0.6), (ACCENT, ACCENT, BLOS_D), 0.5, (BLOS_W,) * 3, 0.25, 4))
        # rest stop + trees + lanterns
        for (x, z) in ((-5, 55), (5, 59)):
            parts += lantern(x, 0, z)
        parts += tree(-4.8, 0, 3.0, "blossom", 600)
        parts += tree(5.0, 0, -4.5, "blossom", 610)
        parts += tree(-5.2, 5.2, 120, "blossom", 620)
        parts += tree(5.4, 5.2, 132, "leaf", 630)
        # spinner posts
        for s in course.spinners:
            parts.append(box((s["cx"], s["y"] + 0.15, s["cz"]), (0.6, 1.3, 0.6), WOOD3, 0.4))
            parts.append(box((s["cx"], s["y"] + 0.9, s["cz"]), (0.9, 0.2, 0.9), (GOLD, GOLD, GOLD_D), 0.3))
        # finish: podium + arch + crown
        fx, fy, fz = course.finish
        for sx in (-3.2, 3.2):
            parts.append(box((sx, fy + 2.0, fz), (0.5, 4.0, 0.5), WOOD3, 0.5))
        parts.append(box((0, fy + 4.0, fz), (7.2, 0.7, 0.6), (GOLD, GOLD, GOLD_D), 0.35, (SUN0,) * 3, 0.3, 8))
        parts.append(box((0, fy + 0.18, fz), (2.4, 0.36, 2.4), (GOLD, GOLD, GOLD_D), 0.4, (SUN0,) * 3, 0.2, 5))
        for cp in course.checkpoints[1:]:
            parts.append(box((cp[0] - 1.6, cp[1] + 1.1, cp[2]), (0.1, 2.2, 0.1), WOOD3, 0.9))
            parts.append(box((cp[0] - 1.6, cp[1] + 0.1, cp[2]), (0.6, 0.2, 0.6), STONE3, 0.5))
        self.static = FaceSet.concat(parts)
        # decals
        dec = []
        for b in course.platforms:
            area = (b[3] - b[0]) * (b[5] - b[2])
            for _ in range(int(area * 0.7)):
                dec.append((rng.uniform(b[0] + 0.3, b[3] - 0.3), b[4] + 0.01, rng.uniform(b[2] + 0.3, b[5] - 0.3), -0.2, K_GRASS, rng.randint(0, 3)))
            for _ in range(int(area * 0.12)):
                dec.append((rng.uniform(b[0] + 0.5, b[3] - 0.5), b[4] + 0.05, rng.uniform(b[2] + 0.5, b[5] - 0.5), -0.2, K_FLOWER, rng.randint(0, 2)))
        for (x, z) in ((-5, 55), (5, 59)):
            dec.append((x, 1.95, z, 0.5, K_GLOW, rng.random() * 6))
        self.decals = np.array(dec, float)
        # prebuilt movers (built at the origin, moved every frame)
        self.bars = {}
        for i, s in enumerate(course.spinners):
            L = s["L"]
            self.bars[i] = FaceSet.concat([
                box((0, 0.4, 0), (2 * L, 0.55, 0.42), (ACCENT, ACCENT, BLOS_D), 0.6, (GOLD, GOLD, GOLD_D), 0.5, 40 + i),
                box((0, 0.4, 0), (2 * L + 0.1, 0.12, 0.5), (WHITE, WHITE, CREAM_D), 1.2, None, 0, 1),
            ])
        self.tiles = []
        for i, t in enumerate(course.tiles):
            main, alt = TILE_COLS[i % 3]
            s = t["size"]
            self.tiles.append(FaceSet.concat([
                box((0, -0.3, 0), (s, 0.6, s), main, 0.6, alt, 0.35, 70 + i),
                box((0, -0.04, 0), (s - 0.5, 0.08, s - 0.5), alt, 0.8),
            ]))
        self.tile_warn = box((0, -0.3, 0), (2.4, 0.6, 2.4), (WHITE, WHITE, CREAM_D), 0.6)
        crown = [box((0, 0.0, 0), (1.3, 0.4, 0.6), (GOLD, GOLD, GOLD_D), 0.25)]
        for dx in (-0.55, 0, 0.55):
            crown.append(box((dx, 0.4, 0), (0.22, 0.5 + (0.2 if dx == 0 else 0), 0.3), (GOLD, GOLD, GOLD_D), 0.2))
            crown.append(box((dx, 0.75 + (0.2 if dx == 0 else 0), 0), (0.18, 0.18, 0.28), (BLOS_L, BLOS_L, ACCENT), 0.2))
        self.crown = FaceSet.concat(crown)

    def dynamic(self, sim, t):
        out = []
        for i, s in enumerate(self.c.spinners):
            a = s["ph"] + s["w"] * sim.t
            out.append(self.bars[i].moved(rot_y_m(a), (0, 0, 0), (s["cx"], s["y"], s["cz"])))
        for i, (tl, st) in enumerate(zip(self.c.tiles, sim.tile_state)):
            if st["state"] == "gone":
                continue
            jit = (0.0, 0.0)
            if st["state"] == "shake":
                jit = (math.sin(t * 2.3 + i) * 0.07, math.cos(t * 1.9 + i) * 0.07)
            y = tl["top"] + (st["y"] if st["state"] == "fall" else 0.0)
            fs = self.tiles[i]
            if st["state"] == "shake" and (t // 3) % 2 == 0:
                fs = self.tile_warn
            out.append(fs.moved(None, (0, 0, 0), (tl["cx"] + jit[0], y, tl["cz"] + jit[1])))
        f = self.c.finish
        out.append(self.crown.moved(rot_y_m(t * 0.04), (0, 0, 0), (f[0], f[1] + 4.9 + math.sin(t * 0.08) * 0.15, f[2])))
        return FaceSet.concat(out)
