"""Pink Sunset Isles: the v2 game scene (platformer + deer viewer) with HUD, FX and sound."""
import math
import numpy as np
import pyxel
from engine import *
from fx import *
from sky import Sky
from deer import Deer
from world import Level

HW, PH = 0.45, 1.4
GRAV, JUMP, WALK, TURN = 0.022, 0.34, 0.15, 0.065
SCALE = 0.75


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


def setup_sound():
    S = pyxel.sounds
    S[0].set("c3e3g3c4", "s", "6", "f", 5)          # jump
    S[1].set("g3c4e4g4", "s", "6", "f", 5)          # double jump
    S[2].set("e4b4", "p", "5", "f", 6)              # coin
    S[3].set("c1c1", "n", "5", "f", 8)              # land
    S[4].set("c3e3g3c4g3c4e4g4c4", "t", "7", "f", 7)  # win
    S[5].set("c3a2f2c2", "t", "6", "f", 8)          # respawn
    S[6].set("c3g3c4e4", "t", "6", "f", 6)          # checkpoint
    S[10].set("e2b2e3g3e3b2a2e3a2e3a3c4a3e3g2d3g2d3g3b3g3d3f2c3f3a3f3c3b2f3b3d4b3f3", "t", "3", "n", 26)
    S[11].set("e1r r r a1r r r g1r r r f1r r r e1r r r a1r r r g1r r r b1r r r ", "s", "2", "n", 26)


class Game:
    def __init__(self):
        self.level = Level()
        self.sky = Sky()
        self.fx = FX()
        self.deer = Deer()
        self.cam = Camera()
        self.cam.pitch = 0.24
        self.mode = "title"   # title | play | win | viewer
        self.t = 0
        self.shading = True
        self.outline = False
        self.anim_override = None
        setup_sound()
        self.music_on = True
        pyxel.play(0, [10], loop=True)
        pyxel.play(1, [11], loop=True)
        self.title_img()
        self.reset(full=True)

    # ------------------------------------------------------------------ setup
    def title_img(self):
        img = pyxel.images[2]
        img.cls(0)
        img.text(2, 2, "PINK SUNSET ISLES", WHITE)

    def reset(self, full=False):
        lv = self.level
        self.spawn = (0.0, 0.01, -2.5) if full else self.spawn
        self.px, self.py, self.pz = self.spawn
        self.vy = 0.0
        self.yaw = 0.0
        self.on_ground = False
        self.jumps = 2
        self.moving = False
        self.squash = 0
        self.shake = 0.0
        self.coyote = 0
        if full:
            self.collected = 0
            for c in lv.coins:
                c[3] = False
            self.time = 0
            self.checkpoint_on = False
            self.cam.yaw = 0.0
            self.deaths = 0
            self.run_t = 0

    # ----------------------------------------------------------------- physics
    def hit(self, x, y, z):
        for b in self.level.solids:
            if x + HW > b[0] and x - HW < b[3] and y + PH > b[1] and y < b[4] and z + HW > b[2] and z - HW < b[5]:
                return b
        return None

    def update(self):
        self.t += 1
        if pyxel.btnp(pyxel.KEY_S):
            self.shading = not self.shading
        if pyxel.btnp(pyxel.KEY_0):
            self.outline = not self.outline
        if pyxel.btnp(pyxel.KEY_M):
            self.music_on = not self.music_on
            pyxel.stop() if not self.music_on else (pyxel.play(0, [10], loop=True), pyxel.play(1, [11], loop=True))
        if pyxel.btnp(pyxel.KEY_TAB):
            self.mode = "viewer" if self.mode != "viewer" else "play"
            self.anim_override = "walk"
        if self.mode == "title":
            self.cam.yaw = 0.0 + math.sin(self.t * 0.01) * 0.4
            self.cam.look_at((self.px, self.py + 1.4, self.pz), 8.5)
            self.fx.update((self.px, self.py, self.pz), self.t)
            if pyxel.btnp(pyxel.KEY_SPACE) or pyxel.btnp(pyxel.KEY_RETURN):
                self.mode = "play"
            return
        if self.mode == "viewer":
            self.update_viewer()
            return
        if pyxel.btnp(pyxel.KEY_R):
            self.reset(full=True)
            self.mode = "play"
        if self.mode == "win":
            self.cam.yaw += 0.01
            self.cam.look_at((self.px, self.py + 1.4, self.pz), 8.0)
            self.fx.update((self.px, self.py, self.pz), self.t)
            if self.t % 6 == 0:
                self.fx.burst((self.level.goal[0], self.level.goal[1] + 4, self.level.goal[2]), 4, K_SPARK, 0, 0.12, 0.2, 40)
            return
        self.time += 1
        self.fx.update((self.px, self.py, self.pz), self.t)
        if pyxel.btn(pyxel.KEY_LEFT):
            self.yaw -= TURN
        if pyxel.btn(pyxel.KEY_RIGHT):
            self.yaw += TURN
        sp = 0.0
        if pyxel.btn(pyxel.KEY_UP):
            sp = WALK * (1.35 if pyxel.btn(pyxel.KEY_SHIFT) else 1.0)
        elif pyxel.btn(pyxel.KEY_DOWN):
            sp = -WALK * 0.6
        self.moving = sp != 0
        self.running = pyxel.btn(pyxel.KEY_SHIFT) and self.moving
        dx, dz = math.sin(self.yaw) * sp, math.cos(self.yaw) * sp
        self.coyote = 6 if self.on_ground else max(0, self.coyote - 1)
        if pyxel.btnp(pyxel.KEY_SPACE):
            if self.coyote > 0 or self.jumps > 0:
                if self.coyote > 0 and self.jumps == 2:
                    pyxel.play(3, 0)
                    self.fx.burst((self.px, self.py + 0.05, self.pz), 6, K_DUST, 0, 0.05, 0.05, 14)
                else:
                    pyxel.play(3, 1)
                    self.fx.burst((self.px, self.py + 0.2, self.pz), 10, K_SPARK, 2, 0.1, 0.0, 16)
                self.vy = JUMP
                self.jumps = max(0, self.jumps - 1) if self.coyote == 0 else 1
                self.coyote = 0
        self.px += dx
        b = self.hit(self.px, self.py, self.pz)
        if b:
            self.px = b[0] - HW - 1e-4 if dx > 0 else b[3] + HW + 1e-4
        self.pz += dz
        b = self.hit(self.px, self.py, self.pz)
        if b:
            self.pz = b[2] - HW - 1e-4 if dz > 0 else b[5] + HW + 1e-4
        was_ground = self.on_ground
        v0 = self.vy
        self.vy = max(-0.6, self.vy - GRAV)
        self.py += self.vy
        self.on_ground = False
        b = self.hit(self.px, self.py, self.pz)
        if b:
            if self.vy < 0:
                self.py = b[4]
                self.on_ground = True
                self.jumps = 2
                if v0 < -0.2:
                    pyxel.play(3, 3)
                    self.fx.burst((self.px, self.py + 0.05, self.pz), 8, K_DUST, 0, 0.07, 0.04, 16)
                    self.shake = 0.12
            else:
                self.py = b[1] - PH - 1e-4
            self.vy = 0
        if self.on_ground and self.moving and self.t % (4 if self.running else 7) == 0:
            self.fx.burst((self.px - math.sin(self.yaw) * 0.3, self.py + 0.05, self.pz - math.cos(self.yaw) * 0.3), 1, K_DUST, 0, 0.02, 0.03, 12)
        if self.py < -14:
            self.deaths += 1
            pyxel.play(3, 5)
            self.reset()
        # coins
        for c in self.level.coins:
            if not c[3] and (c[0] - self.px) ** 2 + (c[1] - self.py - 0.9) ** 2 + (c[2] - self.pz) ** 2 < 1.1:
                c[3] = True
                self.collected += 1
                pyxel.play(2, 2)
                self.fx.burst((c[0], c[1], c[2]), 14, K_SPARK, 0, 0.14, 0.18, 24)
                self.fx.text((c[0], c[1] + 0.5, c[2]), "+1")
        cp = self.level.checkpoint
        if not self.checkpoint_on and (cp[0] - self.px) ** 2 + (cp[2] - self.pz) ** 2 < 1.6 and abs(cp[1] - self.py) < 1.5:
            self.checkpoint_on = True
            self.spawn = (cp[0], cp[1] + 0.05, cp[2] - 1.0)
            pyxel.play(3, 6)
            self.fx.burst((cp[0], cp[1] + 2, cp[2]), 18, K_SPARK, 1, 0.15, 0.2, 28)
            self.fx.text((cp[0], cp[1] + 2.4, cp[2]), "CHECKPOINT")
        g = self.level.goal
        if (g[0] - self.px) ** 2 + (g[2] - self.pz) ** 2 < 2.5 and abs(g[1] - self.py) < 2:
            self.mode = "win"
            pyxel.play(3, 4)
            self.fx.burst((g[0], g[1] + 4, g[2]), 40, K_SPARK, 1, 0.2, 0.25, 40)
        # camera
        self.cam.yaw = lerp_angle(self.cam.yaw, self.yaw, 0.08)
        self.shake *= 0.8
        sh = (np.random.rand(3) - 0.5) * self.shake
        self.cam.look_at((self.px + sh[0], self.py + 1.6 + sh[1], self.pz + sh[2]), 8.0)

    def update_viewer(self):
        if pyxel.btn(pyxel.KEY_LEFT):
            self.cam.yaw -= 0.04
        if pyxel.btn(pyxel.KEY_RIGHT):
            self.cam.yaw += 0.04
        if pyxel.btn(pyxel.KEY_UP):
            self.cam.pitch = min(1.0, self.cam.pitch + 0.02)
        if pyxel.btn(pyxel.KEY_DOWN):
            self.cam.pitch = max(0.05, self.cam.pitch - 0.02)
        for k, a in ((pyxel.KEY_1, "walk"), (pyxel.KEY_2, "run"), (pyxel.KEY_3, "eat"), (pyxel.KEY_4, "idle"), (pyxel.KEY_5, "jump")):
            if pyxel.btnp(k):
                self.anim_override = a
        self.fx.update((self.px, self.py, self.pz), self.t)
        self.cam.look_at((self.px, self.py + 1.4, self.pz), 5.6)

    # ------------------------------------------------------------------- draw
    def anim(self):
        if self.mode == "viewer":
            return self.anim_override or "walk"
        if self.mode == "win":
            return "jump" if (self.t // 20) % 2 else "idle"
        if not self.on_ground:
            return "jump"
        if self.moving:
            return "run" if getattr(self, "running", False) else "walk"
        return "idle"

    def draw_extra(self, kind, param, sx, sy, s, depth):
        t = self.t
        if kind == K_GRASS:
            h = max(1.0, 0.28 * s)
            c = GRASS_D if param < 2 else GRASS_L
            pyxel.line(sx, sy, sx - 1, sy - h, c)
            pyxel.line(sx, sy, sx + 1, sy - h * 0.8, c)
        elif kind == K_FLOWER:
            r = max(1.0, 0.1 * s)
            petal = (WHITE, BLOS_W, BLOS_L)[int(param)]
            for dx, dy in ((r, 0), (-r, 0), (0, -r), (0, r * 0.6)):
                pyxel.rect(sx + dx - r / 2, sy + dy - r / 2 - r, max(1, r), max(1, r), petal)
            pyxel.pset(sx, sy - r, GOLD)
            pyxel.line(sx, sy - r + 1, sx, sy, GRASS_D)
        elif kind == K_PETAL:
            c = (BLOS_L, BLOS_W, ACCENT)[int(param) % 3]
            pyxel.rect(sx, sy, 3 if (t // 6 + int(sx)) % 2 else 2, 2, c)
        elif kind == K_SPARK:
            c = (GOLD, WHITE, SUN0)[int(param * 100) % 3] if param < 1 else (ACCENT, BLOS_W, WHITE)[int(param * 100) % 3]
            if (t + int(sx)) % 3:
                pyxel.rect(sx, sy, 2, 2, c)
        elif kind == K_DUST:
            pyxel.dither(0.5)
            pyxel.circ(sx, sy, max(1, 0.15 * s), CREAM)
            pyxel.dither(1.0)
        elif kind == K_GLOW:
            pul = 1 + math.sin(t * 0.1 + param) * 0.12
            for r, a in ((1.3, 0.22), (0.7, 0.5)):
                pyxel.dither(a)
                pyxel.circ(sx, sy, r * 0.55 * s * pul, LAMP)
            pyxel.dither(1.0)
        elif kind == K_STREAK:
            off = ((t * 0.08 + param * 9) % 9)
            yy = sy + off * 0.3 * s - 4.0
            pyxel.line(sx, yy, sx, yy + max(2, 0.5 * s), WHITE)
        elif kind == K_RIPPLE:
            ph = ((t * 0.03 + param) % 1.0)
            r = ph * 0.5 * s
            pyxel.ellib(sx - r, sy - r * 0.4, r * 2, r * 0.8, WHITE)
        elif kind == K_MIST:
            pyxel.dither(0.35)
            for i in range(3):
                pyxel.circ(sx + math.sin(t * 0.05 + i) * 4, sy + i * 3, 1.0 * s + i, WHITE)
            pyxel.dither(1.0)
        elif kind == K_SHADOW:
            w = 0.6 * s
            pyxel.dither(0.55)
            pyxel.elli(sx - w, sy - w * 0.28, w * 2, w * 0.56, S0)
            pyxel.dither(1.0)
        elif kind == K_COIN:
            ang = t * 0.12 + param
            r = 0.34 * s
            w = max(1.0, abs(math.cos(ang)) * r)
            pyxel.elli(sx - w, sy - r, w * 2, r * 2, GOLD_D)
            if w > 2:
                pyxel.elli(sx - w + 1, sy - r + 1, w * 2 - 2, r * 2 - 2, GOLD)
                pyxel.line(sx - w * 0.4, sy - r * 0.6, sx - w * 0.4, sy + r * 0.2, SUN0)
                pyxel.line(sx, sy - r * 0.35, sx, sy + r * 0.35, GOLD_D)
            if (t // 5 + int(param * 3)) % 9 == 0:
                pyxel.pset(sx + r, sy - r, WHITE)
                pyxel.pset(sx + r + 1, sy - r, WHITE)
                pyxel.pset(sx + r, sy - r - 1, WHITE)
        elif kind == K_CLOUD:
            pass

    def scene_rows(self):
        rows = []
        for c in self.level.coins:
            if not c[3]:
                bob = math.sin(self.t * 0.07 + c[0]) * 0.12
                rows.append((c[0], c[1] + bob, c[2], 0.0, K_COIN, c[0] * 0.7))
        rows += self.fx.rows()
        if self.mode != "viewer":
            rows.append((self.px, self.py + 0.03, self.pz, -4.0, K_SHADOW, 0.0)) if self.ground_below() is not None else None
        return rows

    def ground_below(self):
        best = None
        for b in self.level.solids:
            if b[0] < self.px < b[3] and b[2] < self.pz < b[5] and b[4] <= self.py + 0.1:
                best = b[4] if best is None or b[4] > best else best
        return best

    def draw(self):
        cam = self.cam
        self.sky.draw(cam, self.t)
        lv = self.level
        anim = self.anim()
        air = self.vy
        faces = [lv.static]
        yaw_draw = self.yaw
        pos = (self.px, self.py, self.pz)
        faces.append(self.deer.pose(pos, yaw_draw, anim, self.t, air, SCALE))
        # flags
        g = lv.goal
        faces.append(lv.flag_cloth((g[0], g[1], g[2]), g[1] + 3.5, self.t, ACCENT, BLOS_L, 1.6, 0.9))
        cp = lv.checkpoint
        if self.checkpoint_on:
            faces.append(lv.flag_cloth(cp, cp[1] + 2.15, self.t, GRASS_L, GRASS_M, 0.9, 0.5))
        else:
            faces.append(lv.flag_cloth(cp, cp[1] + 1.2, self.t, STONE_L, STONE_D, 0.9, 0.5))
        fs = FaceSet.concat(faces)
        rows = self.scene_rows()
        ex = np.concatenate([lv.decals, np.array(rows, float).reshape(-1, 6)]) if rows else lv.decals
        # shadow is dimmed under shading off
        render(cam, fs, ex, self.draw_extra, self.shading, self.outline)
        # floating texts
        for x, y, z, life, s in self.fx.texts:
            p = cam.project((x, y, z))
            if p:
                text(p[0] - len(s) * 4, p[1], s, GOLD if s == "+1" else GRASS_L)
        self.draw_hud()

    # -------------------------------------------------------------------- HUD
    def draw_hud(self):
        t = self.t
        if self.mode == "viewer":
            text(10, 8, "DEER VIEWER   Tab: back to game", WHITE)
            text(10, 26, "Arrows rotate   1 walk  2 run  3 eat  4 idle  5 jump", CREAM)
            text(10, H - 22, "S shading   0 outline   M music   Q quit", CREAM)
            return
        if self.mode == "title":
            self.draw_title()
            return
        # clean top bar: solid, thin
        pyxel.rect(0, 0, W, 26, S0)
        pyxel.rect(0, 26, W, 2, BLOS_D)
        # coin icon + count
        pyxel.elli(10, 5, 16, 16, GOLD_D)
        pyxel.elli(12, 7, 12, 12, GOLD)
        pyxel.rect(17, 9, 2, 8, GOLD_D)
        text(32, 7, f"{self.collected:02d}/{len(self.level.coins)}", WHITE, shadow=None)
        secs = self.time // 30
        text(W // 2 - 20, 7, f"{secs // 60}:{secs % 60:02d}", CREAM, shadow=None)
        # double-jump pips
        for i in range(2):
            col = GRASS_L if self.jumps > i else S3
            pyxel.circ(W - 54 + i * 20, 13, 6, BLACK)
            pyxel.circ(W - 54 + i * 20, 13, 4, col)
        text(W - 24, 7, "J", STONE_L, shadow=None)
        # progress to flag
        g = self.level.goal
        prog = max(0.0, min(1.0, self.pz / max(1.0, g[2])))
        x0, x1 = 90 if False else 110, W - 130
        pyxel.rect(x0, 31, x1 - x0, 4, S1)
        pyxel.rect(x0, 31, int((x1 - x0) * prog), 4, BLOS_L)
        if self.checkpoint_on:
            text(10, 32, "CP", GRASS_L)
        if self.mode == "win":
            self.draw_win()
        elif t < 300:
            text(W // 2 - 37 * 4, H - 24, "Arrows move  Shift run  Space jump x2", CREAM)

    def draw_title(self):
        cx = W // 2
        pyxel.rect(0, 70, W, 110, S0)
        pyxel.rect(0, 70, W, 2, BLOS_L)
        pyxel.rect(0, 178, W, 2, BLOS_L)
        title = "PINK SUNSET ISLES"
        wob = int(math.sin(self.t * 0.08) * 3)
        text(cx - len(title) * 8, 90 + wob, title, BLOS_W, scale=4, shadow=ACCENT)
        text(cx - 13 * 8, 140, "A tiny pyxel 3D platformer", CREAM, shadow=None)
        if (self.t // 20) % 2 == 0:
            text(cx - 10 * 8, 160, "PRESS SPACE TO START", GOLD, shadow=None)

    def draw_win(self):
        cx = W // 2
        pyxel.rect(cx - 150, 90, 300, 150, S0)
        pyxel.rectb(cx - 150, 90, 300, 150, BLOS_L)
        pyxel.rectb(cx - 148, 92, 296, 146, BLOS_D)
        text(cx - 10 * 16, 104, "YOU REACHED THE FLAG!", GOLD, scale=2, shadow=None)
        secs = self.time // 30
        text(cx - 15 * 8, 134, f"Coins {self.collected}/{len(self.level.coins)}    Time {secs // 60}:{secs % 60:02d}", WHITE, shadow=None)
        stars = 1 + (self.collected >= 14) + (self.collected == len(self.level.coins))
        for i in range(3):
            x = cx - 44 + i * 34
            c = GOLD if i < stars else S3
            pyxel.tri(x, 176, x + 10, 158, x + 20, 176, c)
            pyxel.tri(x, 166, x + 20, 166, x + 10, 184, c)
        text(cx - 7 * 8, 200, "R: play again", CREAM, shadow=None)
        text(cx - 4 * 8, 216, "Q: quit", STONE_L, shadow=None)
