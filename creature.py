"""Voxel antelope viewer with walk / run / eat animations."""
import math
import random
import pyxel
from engine import *

FUR = (ORANGE, ORANGE, BROWN)
SKINC = (SKIN, SKIN, GREY)
DARK = (NAVY, NAVY, NAVY)
EYE = (BLACK, BLACK, BLACK)


class Creature:
    def __init__(self):
        self.cam = Camera()
        self.cam.yaw = 3.14159 + 0.5
        self.cam.pitch = 0.3
        self.anim = 1
        self.t = 0
        self.shading = True
        self.outline = False
        random.seed(7)
        self.tufts = []
        for _ in range(30):
            a = random.uniform(0, 6.28)
            r = 4.0 * math.sqrt(random.random())
            self.tufts.append((math.cos(a) * r, math.sin(a) * r))

    def parts(self):
        t = self.t
        if self.anim == 1:
            swing, bob, head = math.sin(t * 0.25) * 0.5, 0.0, 0.0
        elif self.anim == 2:
            swing, bob, head = math.sin(t * 0.5) * 0.9, abs(math.sin(t * 0.5)) * 0.15, -0.1
        else:
            swing, bob, head = 0.0, 0.0, 0.95 + math.sin(t * 0.3) * 0.12

        def mk(pivot, rx, dy=0.0):
            def xf(v, is_dir):
                if is_dir:
                    return rot_x(v, rx)
                p = rot_x((v[0] - pivot[0], v[1] - pivot[1], v[2] - pivot[2]), rx)
                return (p[0] + pivot[0], p[1] + pivot[1] + dy, p[2] + pivot[2])
            return xf

        out = []
        C = 0.45
        D = -0.35  # small detail boxes sit on top of bigger faces
        PATCH = (DIRT_D, DIRT_D, BROWN)
        CREAM = (SKIN, SKIN, GREY)
        body = mk((0, 0, 0), 0, bob)
        out += box_faces((0, 1.0, -0.1), (0.9, 0.8, 1.1), FUR, body, C)
        out += box_faces((0, 0.72, -0.1), (0.92, 0.3, 1.0), CREAM, body, C, D)
        out += box_faces((0, 1.0, 0.5), (0.86, 0.7, 0.2), CREAM, body, C, D)  # chest
        out += box_faces((-0.46, 1.1, -0.2), (0.06, 0.3, 0.5), PATCH, body, C, D)  # flank stripes
        out += box_faces((0.46, 1.1, -0.2), (0.06, 0.3, 0.5), PATCH, body, C, D)
        out += box_faces((0, 1.15, -0.7), (0.25, 0.35, 0.15), CREAM, body, C, D)  # tail
        out += box_faces((0, 1.3, 0.45), (0.5, 0.6, 0.5), FUR, body, C)  # neck
        # head group pivots at the neck base
        hp = mk((0, 1.2, 0.45), head, bob)
        out += box_faces((0, 1.8, 0.75), (0.8, 0.7, 0.7), FUR, hp, C)
        out += box_faces((0, 2.17, 0.9), (0.36, 0.06, 0.3), PATCH, hp, C, D)  # forehead patch
        out += box_faces((0, 1.9, 1.11), (0.34, 0.32, 0.04), PATCH, hp, C, D)  # face patch
        out += box_faces((0, 1.55, 1.05), (0.46, 0.34, 0.3), CREAM, hp, C, D)  # muzzle
        out += box_faces((0, 1.62, 1.22), (0.16, 0.1, 0.05), DARK, hp, C, D)  # nose
        for s in (-1, 1):
            out += box_faces((s * 0.27, 1.85, 1.11), (0.2, 0.22, 0.04), (WHITE, WHITE, WHITE), hp, C, D)
            out += box_faces((s * 0.25, 1.83, 1.14), (0.12, 0.16, 0.04), EYE, hp, C, D)
            ear = mk((s * 0.4, 1.95, 0.6), s * 0.0, bob)
            out += box_faces((s * 0.62, 2.0, 0.6), (0.4, 0.14, 0.3), FUR, hp, C, D)
            out += box_faces((s * 0.62, 2.0, 0.66), (0.3, 0.16, 0.16), CREAM, hp, C, D - 0.1)
            out += box_faces((s * 0.22, 2.8, 0.5), (0.15, 1.0, 0.15), DARK, hp, C)  # horns
        # legs: cream upper, grey sock, navy hoof
        for i, (lx, lz) in enumerate([(-0.28, 0.35), (0.28, 0.35), (-0.28, -0.5), (0.28, -0.5)]):
            sgn = 1 if (i == 0 or i == 3) else -1
            lg = mk((lx, 0.7, lz), swing * sgn, bob)
            out += box_faces((lx, 0.5, lz), (0.26, 0.4, 0.26), CREAM, lg, C)
            out += box_faces((lx, 0.25, lz), (0.24, 0.2, 0.24), (GREY, GREY, BLUE), lg, C)
            out += box_faces((lx, 0.08, lz), (0.28, 0.16, 0.3), DARK, lg, C)
        return out

    def update(self):
        self.t += 1
        if pyxel.btn(pyxel.KEY_LEFT):
            self.cam.yaw -= 0.05
        if pyxel.btn(pyxel.KEY_RIGHT):
            self.cam.yaw += 0.05
        if pyxel.btn(pyxel.KEY_UP):
            self.cam.pitch = min(1.2, self.cam.pitch + 0.03)
        if pyxel.btn(pyxel.KEY_DOWN):
            self.cam.pitch = max(0.0, self.cam.pitch - 0.03)
        for k, a in ((pyxel.KEY_1, 1), (pyxel.KEY_2, 2), (pyxel.KEY_3, 3)):
            if pyxel.btnp(k):
                self.anim = a
        if pyxel.btnp(pyxel.KEY_S):
            self.shading = not self.shading
        if pyxel.btnp(pyxel.KEY_0):
            self.outline = not self.outline
        self.cam.look_at((0, 1.5, 0), 5.8)

    def draw(self):
        pyxel.cls(SKY)
        cam = self.cam
        n = 28
        fill_polygon_flat(cam, [(math.cos(i * 6.2832 / n) * 4.3, 0, math.sin(i * 6.2832 / n) * 4.3) for i in range(n)], BLUE)
        fill_polygon_flat(cam, [(math.cos(i * 6.2832 / n) * 4.0, 0.01, math.sin(i * 6.2832 / n) * 4.0) for i in range(n)], GRASS_D)
        for gx, gz in self.tufts:
            p = cam.project((gx, 0.02, gz))
            q = cam.project((gx, 0.3, gz))
            if p and q:
                pyxel.line(p[0], p[1], q[0], q[1], GRASS)
        # shadow
        fill_polygon_flat(cam, [(math.cos(i * 6.2832 / 12) * 0.9, 0.02, math.sin(i * 6.2832 / 12) * 0.9) for i in range(12)], BLUE)
        render(cam, self.parts(), (), self.shading, self.outline)
        pyxel.text(2, 2, "Arrows:Rotate S:Shade 0:Outline Tab:Game", WHITE)
        pyxel.text(2, 10, "1:Walk 2:Run 3:Eat", WHITE)
