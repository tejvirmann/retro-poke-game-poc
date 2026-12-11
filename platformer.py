"""3D collision platformer: collect coins across floating islands."""
import math
import random
import pyxel
from engine import *

GRASS_COLS = (GRASS, DIRT, DIRT_D)
LEAF_COLS = (GRASS, GRASS_D, BLUE)
TRUNK_COLS = (DIRT, DIRT, BROWN)
ROCK_COLS = (GREY, GREY, BLUE)

# (x0, y0, z0, x1, y1, z1) top is y1
PLATFORMS = [
    (-4, -6, -4, 4, 0, 4),
    (-1, -6, 7, 3, 1.5, 11),
    (4, -6, 8, 8, 3, 13),
    (9, -6, 10, 13, 4.5, 14),
    (10, -6, 17, 14, 6, 21),
    (5, -6, 22, 9, 7.5, 26),
    (-1, -6, 23, 3, 9, 27),
    (-6, -6, 27, -2, 10.5, 31),
]
HW, PH = 0.35, 0.9
GRAV, JUMP, SPEED, TURN = 0.022, 0.33, 0.17, 0.07


class Platformer:
    def __init__(self):
        random.seed(3)
        self.solids = list(PLATFORMS)
        self.faces = []
        for b in PLATFORMS:
            c = ((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2)
            self.faces += box_faces(c, (b[3] - b[0], b[4] - b[1], b[5] - b[2]), GRASS_COLS, cell=2.5)
            # decor: rocks
            for _ in range(2):
                rx = random.uniform(b[0] + 0.5, b[3] - 0.5)
                rz = random.uniform(b[2] + 0.5, b[5] - 0.5)
                self.faces += box_faces((rx, b[4] + 0.12, rz), (0.5, 0.25, 0.4), ROCK_COLS, cell=9)
        # trees on platforms 2 and 4, 5
        for pi in (2, 4, 5):
            b = PLATFORMS[pi]
            tx, tz = b[3] - 1.1, b[5] - 1.1
            self.faces += box_faces((tx, b[4] + 1.0, tz), (0.5, 2.0, 0.5), TRUNK_COLS, cell=9)
            self.faces += box_faces((tx, b[4] + 2.9, tz), (2.2, 1.8, 2.2), LEAF_COLS, cell=9)
            self.solids.append((tx - 0.25, b[4], tz - 0.25, tx + 0.25, b[4] + 2.0, tz + 0.25))
        # flag
        g = PLATFORMS[-1]
        self.flag = ((g[0] + g[3]) / 2, g[4], (g[2] + g[5]) / 2)
        fx, fy, fz = self.flag
        self.faces += box_faces((fx, fy + 1.5, fz), (0.12, 3.0, 0.12), (BROWN, BROWN, DIRT_D), cell=9)
        self.faces += box_faces((fx + 0.6, fy + 2.6, fz), (1.1, 0.7, 0.06), (PINK, PINK, DIRT_D), cell=9)
        # coins: 3 per platform on first 7
        self.coins = []
        for pi in range(7):
            b = PLATFORMS[pi]
            mx, mz = (b[0] + b[3]) / 2, (b[2] + b[5]) / 2
            for k in (-1, 0, 1):
                self.coins.append([mx + k * (b[3] - b[0]) * 0.28, b[4] + 1.3 + (0.5 if k == 0 else 0), mz, False])
        self.total = len(self.coins)
        self.cam = Camera()
        self.cam.pitch = 0.5
        self.shading = True
        self.reset(full=True)

    def reset(self, full=False):
        self.px, self.py, self.pz = 0.0, 0.01, -1.0
        self.vy = 0.0
        self.yaw = 0.0
        self.on_ground = False
        self.jumps = 2
        self.t = 0
        self.moving = False
        if full:
            self.collected = 0
            self.won = False
            for c in self.coins:
                c[3] = False
            self.cam.yaw = 0.0

    def hit(self, x, y, z):
        for b in self.solids:
            if x + HW > b[0] and x - HW < b[3] and y + PH > b[1] and y < b[4] and z + HW > b[2] and z - HW < b[5]:
                return b
        return None

    def update(self):
        self.t += 1
        if pyxel.btnp(pyxel.KEY_S):
            self.shading = not self.shading
        if pyxel.btnp(pyxel.KEY_R):
            self.reset(full=True)
        if pyxel.btn(pyxel.KEY_LEFT):
            self.yaw -= TURN
        if pyxel.btn(pyxel.KEY_RIGHT):
            self.yaw += TURN
        sp = 0.0
        if pyxel.btn(pyxel.KEY_UP):
            sp = SPEED
        elif pyxel.btn(pyxel.KEY_DOWN):
            sp = -SPEED * 0.6
        self.moving = sp != 0
        dx, dz = math.sin(self.yaw) * sp, math.cos(self.yaw) * sp
        if pyxel.btnp(pyxel.KEY_SPACE) and self.jumps > 0:
            self.vy = JUMP
            self.jumps -= 1
        # horizontal
        self.px += dx
        b = self.hit(self.px, self.py, self.pz)
        if b:
            self.px = b[0] - HW - 1e-4 if dx > 0 else b[3] + HW + 1e-4
        self.pz += dz
        b = self.hit(self.px, self.py, self.pz)
        if b:
            self.pz = b[2] - HW - 1e-4 if dz > 0 else b[5] + HW + 1e-4
        # vertical
        self.vy -= GRAV
        self.py += self.vy
        self.on_ground = False
        b = self.hit(self.px, self.py, self.pz)
        if b:
            if self.vy < 0:
                self.py = b[4]
                self.on_ground = True
                self.jumps = 2
            else:
                self.py = b[1] - PH - 1e-4
            self.vy = 0
        if self.py < -12:
            self.reset()
        # coins
        for c in self.coins:
            if not c[3] and (c[0] - self.px) ** 2 + (c[1] - self.py - 0.5) ** 2 + (c[2] - self.pz) ** 2 < 1.0:
                c[3] = True
                self.collected += 1
        fx, fy, fz = self.flag
        if (fx - self.px) ** 2 + (fz - self.pz) ** 2 < 4 and abs(fy - self.py) < 2:
            self.won = True
        # camera follows behind player
        self.cam.yaw = lerp_angle(self.cam.yaw, self.yaw, 0.1)
        self.cam.look_at((self.px, self.py + 1.0, self.pz), 7.5)

    def ground_below(self):
        best = None
        for b in self.solids:
            if self.px > b[0] and self.px < b[3] and self.pz > b[2] and self.pz < b[5] and b[4] <= self.py + 0.05:
                if best is None or b[4] > best:
                    best = b[4]
        return best

    def player_faces(self):
        wob = math.sin(self.t * 0.5) * 0.35 if self.moving and self.on_ground else 0
        yaw = self.yaw

        def xf_for(pivot, rx):
            def xf(v, is_dir):
                if is_dir:
                    return rot_y(rot_x(v, rx), yaw)
                p = rot_x((v[0] - pivot[0], v[1] - pivot[1], v[2] - pivot[2]), rx)
                p = (p[0] + pivot[0], p[1] + pivot[1], p[2] + pivot[2])
                p = rot_y(p, yaw)
                return (p[0] + self.px, p[1] + self.py, p[2] + self.pz)
            return xf

        out = []
        none = xf_for((0, 0, 0), 0)
        out += box_faces((0, 0.38, 0), (0.62, 0.62, 0.5), (PINK, PINK, DIRT_D), none, 9, -1.5)
        out += box_faces((0, 0.82, 0), (0.62, 0.5, 0.56), (NAVY, NAVY, NAVY), none, 9, -1.5)
        for s in (-1, 1):
            out += box_faces((s * 0.38, 0.4, 0), (0.1, 0.5, 0.3), (NAVY, NAVY, NAVY), xf_for((s * 0.38, 0.65, 0), wob * s), 9, -1.5)
            out += box_faces((s * 0.17, 0.05, 0.05), (0.22, 0.1, 0.34), (NAVY, NAVY, NAVY), none, 9, -1.5)
        return out

    def draw(self):
        pyxel.cls(SKY)
        extras = []
        faces = list(self.faces) + self.player_faces()
        # shadow
        g = self.ground_below()
        if g is not None:
            gy = g + 0.02
            r = 0.45
            ring = [(self.px + math.cos(a) * r, gy, self.pz + math.sin(a) * r) for a in [i * math.pi / 5 for i in range(10)]]
            extras.append(((self.px, gy, self.pz), -3.0, lambda sx, sy, s, ring=ring: fill_polygon_flat(self.cam, ring, GRASS_D)))
        # coins
        for c in self.coins:
            if c[3]:
                continue
            ang = self.t * 0.12
            def coin(sx, sy, s, ang=ang):
                r = 0.35 * s
                w = max(1, abs(math.cos(ang)) * r)
                pyxel.elli(sx - w, sy - r, w * 2, r * 2, GOLD_D)
                if w > 2:
                    pyxel.elli(sx - w + 1, sy - r + 1, w * 2 - 2, r * 2 - 2, GOLD)
            extras.append(((c[0], c[1], c[2]), 0.0, coin))
        render(self.cam, faces, extras, self.shading)
        pyxel.rect(0, H - 8, W, 8, BLACK)
        pyxel.text(2, 2, f"COINS {self.collected}/{self.total}", WHITE)
        pyxel.text(2, H - 6, "Arrows:Move Space:Jump x2 S:Shade", WHITE)
        if self.won:
            pyxel.rect(30, 48, 100, 22, BLACK)
            pyxel.text(52, 52, "YOU REACHED THE FLAG!", GOLD)
            pyxel.text(46, 60, f"{self.collected}/{self.total} coins  R: restart", WHITE)
