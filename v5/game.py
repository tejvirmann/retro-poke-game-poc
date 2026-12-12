"""Pink Sunset Isles: the v2 game scene (platformer + deer viewer) with HUD, FX and sound."""
import math
import numpy as np
import pyxel
from engine import *
from fx import *
from sky import Sky
from characters import make_all
from world import Level
from ui import text, ctext

import os as _os
if _os.environ.get("MUTE"):          # silent dev/test runs
    pyxel.play = lambda *a, **k: None

GRAV, JUMP, WALK, TURN = 0.022, 0.34, 0.15, 0.065


def setup_sound():
    S = pyxel.sounds
    S[0].set("c3e3g3c4", "s", "6", "f", 5)          # jump
    S[1].set("g3c4e4g4", "s", "6", "f", 5)          # double jump
    S[2].set("e4b4", "p", "5", "f", 6)              # coin
    S[3].set("c1c1", "n", "5", "f", 8)              # land
    S[4].set("c3e3g3c4g3c4e4g4c4", "t", "7", "f", 7)  # win
    S[5].set("c3a2f2c2", "t", "6", "f", 8)          # respawn
    S[6].set("c3g3c4e4", "t", "6", "f", 6)          # checkpoint
    S[7].set("c2g1c1", "n", "7", "f", 6)             # bonk
    S[8].set("c3", "p", "6", "f", 10)               # countdown tick
    S[9].set("c4g4", "p", "7", "f", 12)             # GO
    S[10].set("e2b2e3g3e3b2a2e3a2e3a3c4a3e3g2d3g2d3g3b3g3d3f2c3f3a3f3c3b2f3b3d4b3f3", "t", "3", "n", 26)
    S[11].set("e1r r r a1r r r g1r r r f1r r r e1r r r a1r r r g1r r r b1r r r ", "s", "2", "n", 26)


class Game:
    def __init__(self):
        self.level = Level()
        self.sky = Sky()
        self.fx = FX()
        self.chars = make_all()
        self.ci = 0
        self.cam = Camera()
        self.cam.pitch = 0.24
        self.mode = "title"   # title | play | win | viewer | race
        self.game_mode = "race"   # race (default) | explore
        self.race = None
        self.t = 0
        self.shading = True
        self.outline = False
        self.anim_override = None
        setup_sound()
        import os
        self.music_on = not os.environ.get("MUTE")   # MUTE=1 is for silent dev/test runs
        if self.music_on:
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

    def start_race(self):
        from racemode import RaceMode
        self.mode = "race"
        self.race = RaceMode(self)

    # ----------------------------------------------------------------- physics
    @property
    def ch(self):
        return self.chars[self.ci]

    def hit(self, x, y, z):
        HW, PH = self.ch.hw, self.ch.ph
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
        if self.mode == "race":
            if pyxel.btnp(pyxel.KEY_R):
                self.start_race()
            elif pyxel.btnp(pyxel.KEY_T):
                self.mode = "title"
                self.reset(full=True)
            else:
                self.race.update()
            return
        if pyxel.btnp(pyxel.KEY_TAB):
            self.mode = "viewer" if self.mode != "viewer" else "play"
            self.anim_override = "walk"
        if self.mode == "title":
            if pyxel.btnp(pyxel.KEY_LEFT):
                self.ci = (self.ci - 1) % len(self.chars)
            if pyxel.btnp(pyxel.KEY_RIGHT):
                self.ci = (self.ci + 1) % len(self.chars)
            self.yaw = math.pi + math.sin(self.t * 0.03) * 0.5   # face the camera
            self.cam.yaw = math.sin(self.t * 0.01) * 0.3
            self.cam.look_at((self.px, self.py + 1.9, self.pz), 6.4)
            self.fx.update((self.px, self.py, self.pz), self.t)
            if pyxel.btnp(pyxel.KEY_UP) or pyxel.btnp(pyxel.KEY_DOWN):
                self.game_mode = "explore" if self.game_mode == "race" else "race"
            if pyxel.btnp(pyxel.KEY_SPACE) or pyxel.btnp(pyxel.KEY_RETURN):
                if self.game_mode == "race":
                    self.start_race()
                else:
                    self.mode = "play"
                    self.yaw = 0.0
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
            self.px = b[0] - self.ch.hw - 1e-4 if dx > 0 else b[3] + self.ch.hw + 1e-4
        self.pz += dz
        b = self.hit(self.px, self.py, self.pz)
        if b:
            self.pz = b[2] - self.ch.hw - 1e-4 if dz > 0 else b[5] + self.ch.hw + 1e-4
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
                self.py = b[1] - self.ch.ph - 1e-4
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
        if pyxel.btnp(pyxel.KEY_C):
            self.ci = (self.ci + 1) % len(self.chars)
        for k, a in ((pyxel.KEY_1, "walk"), (pyxel.KEY_2, "run"), (pyxel.KEY_3, "eat"), (pyxel.KEY_4, "idle"), (pyxel.KEY_5, "jump")):
            if pyxel.btnp(k):
                self.anim_override = a
        self.fx.update((self.px, self.py, self.pz), self.t)
        self.cam.look_at((self.px, self.py + 1.3, self.pz), 5.0)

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
            pyxel.line(sx, sy, sx - 2, sy - h, c)
            pyxel.line(sx + 1, sy, sx - 1, sy - h, c)
            pyxel.line(sx, sy, sx + 2, sy - h * 0.8, c)
        elif kind == K_FLOWER:
            r = max(1.0, 0.1 * s)
            petal = (WHITE, BLOS_W, BLOS_L)[int(param)]
            for dx, dy in ((r, 0), (-r, 0), (0, -r), (0, r * 0.6)):
                pyxel.rect(sx + dx - r / 2, sy + dy - r / 2 - r, max(1, r), max(1, r), petal)
            pyxel.pset(sx, sy - r, GOLD)
            pyxel.line(sx, sy - r + 1, sx, sy, GRASS_D)
        elif kind == K_PETAL:
            c = (BLOS_L, BLOS_W, ACCENT)[int(param) % 3]
            pyxel.rect(sx, sy, 5 if (t // 6 + int(sx)) % 2 else 3, 3, c)
        elif kind == K_SPARK:
            c = (GOLD, WHITE, SUN0)[int(param * 100) % 3] if param < 1 else (ACCENT, BLOS_W, WHITE)[int(param * 100) % 3]
            if (t + int(sx)) % 3:
                pyxel.rect(sx, sy, 4, 4, c)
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
        if self.mode == "race":
            self.race.draw()
            return
        cam = self.cam
        self.sky.draw(cam, self.t)
        lv = self.level
        anim = self.anim()
        air = self.vy
        faces = [lv.static]
        yaw_draw = self.yaw
        pos = (self.px, self.py, self.pz)
        faces.append(self.ch.pose(pos, yaw_draw, anim, self.t, air))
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
            text(28, 22, f"CHARACTER VIEWER  -  {self.ch.name}", WHITE, 4)
            text(28, 72, "Arrows rotate    C next character", CREAM, 3)
            text(28, 102, "1 walk   2 run   3 eat   4 idle   5 jump", CREAM, 3)
            text(28, H - 52, "Tab: back to game    S: shading    0: outline    Q: quit", CREAM, 3)
            return
        if self.mode == "title":
            self.draw_title()
            return
        bar = 64
        pyxel.rect(0, 0, W, bar, S0)
        pyxel.rect(0, bar, W, 3, BLOS_D)
        pyxel.elli(24, 16, 32, 32, GOLD_D)
        pyxel.elli(28, 20, 24, 24, GOLD)
        pyxel.rect(39, 24, 4, 16, GOLD_D)
        text(72, 20, f"{self.collected:02d}/{len(self.level.coins)}", WHITE, 4, shadow=None)
        secs = self.time // 30
        ctext(20, f"{secs // 60}:{secs % 60:02d}", CREAM, 4, None)
        text(W - 14 * 16 - 190, 20, self.ch.name.upper(), BLOS_L, 4, shadow=None)
        for i in range(2):
            col = GRASS_L if self.jumps > i else S3
            pyxel.circ(W - 140 + i * 44, 32, 15, BLACK)
            pyxel.circ(W - 140 + i * 44, 32, 10, col)
        text(W - 56, 20, "J", STONE_L, 4, shadow=None)
        # flag progress
        g = self.level.goal
        prog = max(0.0, min(1.0, self.pz / max(1.0, g[2])))
        x0, x1 = W // 2 - 260, W // 2 + 260
        pyxel.rect(x0, bar + 18, x1 - x0, 8, S0)
        pyxel.rect(x0 + 2, bar + 20, int((x1 - x0 - 4) * prog), 4, BLOS_L)
        pyxel.circ(x0 + 2 + int((x1 - x0 - 4) * prog), bar + 22, 8, WHITE)
        pyxel.rect(x1 + 8, bar + 8, 4, 28, WOOD_L)
        pyxel.rect(x1 + 12, bar + 8, 18, 12, ACCENT)
        if self.checkpoint_on:
            text(24, bar + 18, "CHECKPOINT", GRASS_L, 3)
        if self.mode == "win":
            self.draw_win()
        elif t < 300:
            ctext(H - 70, "Arrows move   Shift run   Space jump x2", CREAM, 4)

    def draw_title(self):
        pyxel.rect(0, 20, W, 166, S0)
        pyxel.rect(0, 20, W, 4, BLOS_L)
        pyxel.rect(0, 182, W, 4, BLOS_L)
        wob = int(math.sin(self.t * 0.08) * 5)
        ctext(46 + wob, "PINK SUNSET ISLES", BLOS_W, 9, ACCENT)
        race = self.game_mode == "race"
        ctext(112, "<  BEAN RACE  >" if race else "<  EXPLORE  >", WHITE, 4, ACCENT)
        ctext(142, "Race NPC beans through spinners and bonk-bots" if race else "Free roam the pink sunset isles", CREAM, 2, None)
        if (self.t // 20) % 2 == 0:
            ctext(160, "PRESS SPACE TO START", GOLD, 2, None)
        ctext(194, "Up/Down: mode    Left/Right: character", CREAM, 2)
        ch = self.ch
        ctext(H - 104, f"<  {ch.name}  >", WHITE, 5)
        ctext(H - 58, ch.blurb, CREAM, 3, None)
        n = len(self.chars)
        for i in range(n):
            pyxel.circ(W // 2 - (n - 1) * 18 + i * 36, H - 24, 8 if i == self.ci else 5, GOLD if i == self.ci else S3)

    def draw_win(self):
        cx = W // 2
        pyxel.rect(cx - 340, 150, 680, 380, S0)
        pyxel.rectb(cx - 340, 150, 680, 380, BLOS_L)
        pyxel.rectb(cx - 334, 156, 668, 368, BLOS_D)
        ctext(184, "YOU REACHED THE FLAG!", GOLD, 5, None)
        secs = self.time // 30
        ctext(262, f"Coins {self.collected}/{len(self.level.coins)}     Time {secs // 60}:{secs % 60:02d}", WHITE, 4, None)
        stars = 1 + (self.collected >= 14) + (self.collected == len(self.level.coins))
        for i in range(3):
            x = cx - 105 + i * 80
            c = GOLD if i < stars else S3
            pyxel.tri(x, 400, x + 26, 352, x + 52, 400, c)
            pyxel.tri(x, 372, x + 52, 372, x + 26, 422, c)
        ctext(446, "R: play again", CREAM, 4, None)
        ctext(484, "Q: quit", STONE_L, 3, None)
