"""Race mode (the default): sprint a sky obstacle course against NPC beans, dodge spinners and bonk-bots.

Single player for now. All outcomes come from race.RaceSim, which takes one `Input` per frame; the
local keyboard is just one input source (NPC racers use another), so remote players can plug in later.
"""
import math
import os
import numpy as np
import pyxel
from engine import *
from fx import K_SHADOW, K_SPARK, K_DUST
from ui import text, ctext
from race import RaceSim, Input, AIBrain, FPS, QUALIFY, COUNTDOWN, NOINPUT
from course import CourseVisuals
from race import Course
from characters import make_beans, make_robot

TEXT_COL = GOLD


def fmt(frames):
    s = frames / FPS
    return f"{int(s // 60)}:{s % 60:04.1f}"


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


class RaceMode:
    def __init__(self, game):
        g = self.g = game
        if not hasattr(g, "_cv"):
            g._cv = CourseVisuals(Course())
            g._beans = make_beans()
            g._bot_char = make_robot()
        self.cv = g._cv
        rivals = [b for b in g._beans if b.name != g.ch.name][:5]
        self.sim = RaceSim(self.cv.c, rivals, g.ch, seed=int(os.environ.get("SEED", pyxel.rndi(1, 9999))))
        self.pl = self.sim.racers[0]
        self.auto = None
        if os.environ.get("AUTOPLAY"):
            import random
            self.auto = AIBrain(self.pl, random.Random(5), 9)
            self.auto.skill, self.auto.spd = 0.85, 1.0
        self.t = 0
        self.banner = 0
        self.g.fx.bits.clear()
        self.g.fx.texts.clear()
        g.cam.yaw, g.cam.pitch = 0.0, 0.26
        self.msg = ""

    # ------------------------------------------------------------------ input
    def read_input(self):
        if self.auto and self.sim.phase == "race":
            return self.auto.think(self.sim, self.sim.live_solids())
        turn = (1 if pyxel.btn(pyxel.KEY_RIGHT) else 0) - (1 if pyxel.btn(pyxel.KEY_LEFT) else 0)
        fwd = (1 if pyxel.btn(pyxel.KEY_UP) else 0) - (1 if pyxel.btn(pyxel.KEY_DOWN) else 0)
        return Input(turn, fwd, pyxel.btn(pyxel.KEY_SHIFT), pyxel.btnp(pyxel.KEY_SPACE), 1.0)

    # ------------------------------------------------------------------ update
    def update(self):
        g, sim, pl = self.g, self.sim, self.pl
        self.t += 1
        for ev in sim.step(self.read_input()):
            self.handle(ev)
        if sim.phase == "countdown" and sim.t in (30, 60, 90):
            pyxel.play(3, 8)
        g.t += 1
        g.fx.update((pl.x, pl.y, pl.z), g.t)
        cam = g.cam
        if sim.phase == "over" or pl.finish_t is not None:
            cam.yaw += 0.012
        else:
            cam.yaw = lerp_angle(cam.yaw, pl.yaw, 0.08)
        g.shake *= 0.8
        sh = (np.random.rand(3) - 0.5) * g.shake
        cam.look_at((pl.x + sh[0], pl.y + 1.6 + sh[1], pl.z + sh[2]), 8.0 if sim.phase != "over" else 9.5)

    def handle(self, ev):
        g, pl = self.g, self.pl
        kind, r = ev[0], ev[1]
        near = r is not None and (abs(r.x - pl.x) + abs(r.z - pl.z)) < 30
        if kind == "go":
            pyxel.play(3, 9)
        elif kind == "jump" and r.is_player:
            pyxel.play(3, 1 if ev[2] else 0)
            if ev[2]:
                g.fx.burst((r.x, r.y + 0.2, r.z), 10, K_SPARK, 2, 0.1, 0.0, 16)
            else:
                g.fx.burst((r.x, r.y + 0.05, r.z), 6, K_DUST, 0, 0.05, 0.05, 14)
        elif kind == "land" and near:
            g.fx.burst((r.x, r.y + 0.05, r.z), 6, K_DUST, 0, 0.07, 0.04, 14)
            if r.is_player:
                pyxel.play(3, 3)
                g.shake = 0.12
        elif kind == "bonk" and near:
            g.fx.burst((r.x, r.y + 1.0, r.z), 12, K_SPARK, 1, 0.16, 0.18, 20)
            if r.is_player:
                pyxel.play(3, 7)
                g.fx.text((r.x, r.y + 2.2, r.z), "BONK!")
                g.shake = 0.35
        elif kind == "fall":
            if r.is_player:
                pyxel.play(3, 5)
                g.fx.text((r.x, r.y + 2.0, r.z), "WHOOPS!")
                g.cam.yaw = r.yaw
        elif kind == "checkpoint" and r.is_player:
            pyxel.play(3, 6)
            g.fx.burst((r.x, r.y + 1.5, r.z), 16, K_SPARK, 1, 0.15, 0.2, 26)
            g.fx.text((r.x, r.y + 2.4, r.z), "CHECKPOINT")
        elif kind == "finish":
            if r.is_player:
                pyxel.play(3, 4)
                g.fx.burst((r.x, r.y + 1.5, r.z), 40, K_SPARK, 1, 0.2, 0.25, 40)
                self.banner = 120
            elif near:
                g.fx.burst((r.x, r.y + 1.5, r.z), 14, K_SPARK, 0, 0.14, 0.2, 26)

    # ------------------------------------------------------------------- draw
    def anim(self, r):
        if r.finish_t is not None:
            return "jump" if ((self.g.t // 18) + r.idx) % 2 else "idle"
        if r.stun > 0 or not r.on_ground:
            return "jump"
        if r.moving:
            return "run" if r.running else "walk"
        return "idle"

    def draw(self):
        g, sim, cam, cv = self.g, self.sim, self.g.cam, self.cv
        t = g.t
        g.sky.draw(cam, t)
        faces = [cv.static, cv.dynamic(sim, t)]
        rows = []
        solids = sim.live_solids()
        for r in sim.racers:
            if abs(r.x - cam.pos[0]) + abs(r.z - cam.pos[2]) > 110:
                continue
            faces.append(r.char.pose((r.x, r.y, r.z), r.yaw, self.anim(r), t + r.idx * 5, r.vy))
            gy = sim.ground_at(r.x, r.z, r.y, solids)
            if gy is not None:
                rows.append((r.x, gy + 0.03, r.z, -4.0, K_SHADOW, 0.0))
        bc = g._bot_char
        for b in sim.bots:
            faces.append(bc.pose((b["x"], b["y"], b["cz"]), math.pi / 2 if b["dx"] >= 0 else -math.pi / 2, "run", t, 0.0))
            rows.append((b["x"], b["y"] + 0.03, b["cz"], -4.0, K_SHADOW, 0.0))
        for i, cp in enumerate(self.cv.c.checkpoints[1:], 1):
            on = self.pl.cp >= i
            faces.append(g.level.flag_cloth((cp[0] - 1.6, cp[1], cp[2]), cp[1] + (2.15 if on else 1.2), t,
                                            GRASS_L if on else STONE_L, GRASS_M if on else STONE_D, 1.0, 0.55))
        fs = FaceSet.concat(faces)
        rows += g.fx.rows()
        ex = np.concatenate([cv.decals, np.array(rows, float).reshape(-1, 6)])
        render(cam, fs, ex, g.draw_extra, g.shading, g.outline)
        self.draw_overlays()
        self.draw_hud()

    def draw_overlays(self):
        g, cam = self.g, self.g.cam
        for r in self.sim.racers:
            p = cam.project((r.x, r.y + r.ph * r.char.scale + 0.45, r.z))
            if not p or p[2] > 38:
                continue
            tint = getattr(r.char, "tint", WHITE)
            if r.is_player:
                x, y = p[0], p[1] - 6
                pyxel.tri(x - 12, y - 18, x + 12, y - 18, x, y, BLACK)
                pyxel.tri(x - 9, y - 16, x + 9, y - 16, x, y - 4, GOLD)
            else:
                w = len(r.name) * 8
                text(p[0] - w, p[1] - 22, r.name, tint, 2)
        for x, y, z, life, s in g.fx.texts:
            p = cam.project((x, y, z))
            if p:
                text(p[0] - len(s) * 4 * 2, p[1], s, GOLD if s != "WHOOPS!" and s != "BONK!" else BLOS_L, 2)

    def draw_hud(self):
        sim, pl = self.sim, self.pl
        bar = 64
        pyxel.rect(0, 0, W, bar, S0)
        pyxel.rect(0, bar, W, 3, BLOS_D)
        place = sim.place(pl)
        text(24, 18, f"{place}/{len(sim.racers)}", GOLD, 5, None)
        ctext(20, fmt(sim.race_t), CREAM, 4, None)
        text(W - 14 * 16 - 190, 20, pl.char.name.upper(), BLOS_L, 4, shadow=None)
        for i in range(2):
            col = GRASS_L if pl.jumps > i else S3
            pyxel.circ(W - 140 + i * 44, 32, 15, BLACK)
            pyxel.circ(W - 140 + i * 44, 32, 10, col)
        text(W - 56, 20, "J", STONE_L, 4, shadow=None)
        # progress track with every racer's dot
        x0, x1 = W // 2 - 300, W // 2 + 300
        pyxel.rect(x0, bar + 18, x1 - x0, 8, S0)
        pyxel.rect(x0 + 2, bar + 20, x1 - x0 - 4, 4, BLOS_D)
        fz = sim.c.finish[2]
        for r in sorted(sim.racers, key=lambda r: r.is_player):
            p = max(0.0, min(1.0, r.z / fz))
            cx = x0 + 2 + int((x1 - x0 - 4) * p)
            if r.is_player:
                pyxel.circ(cx, bar + 22, 10, BLACK)
                pyxel.circ(cx, bar + 22, 7, GOLD)
            else:
                pyxel.circ(cx, bar + 22, 7, BLACK)
                pyxel.circ(cx, bar + 22, 5, getattr(r.char, "tint", WHITE))
        pyxel.rect(x1 + 12, bar + 8, 4, 28, WOOD_L)
        pyxel.rect(x1 + 16, bar + 8, 18, 12, GOLD)
        text(24, bar + 14, f"CP {pl.cp}/{len(sim.c.checkpoints) - 1}", GRASS_L if pl.cp else STONE_L, 3)
        if sim.phase == "countdown":
            n = 3 - sim.t // FPS
            s = str(n) if sim.t < 3 * FPS else "GO!"
            if sim.t >= 3 * FPS or True:
                wob = (sim.t % FPS) / FPS
                scale = 22 - int(wob * 6)
                ctext(H // 2 - 150, s, GOLD, scale, ACCENT)
            ctext(H - 90, "Arrows move   Shift sprint   Space jump x2", CREAM, 4)
        elif sim.phase == "race":
            if sim.race_t < 36:
                ctext(H // 2 - 150, "GO!", GOLD, 22, ACCENT)
            if self.banner > 0:
                self.banner -= 1
                ctext(H // 2 - 130, "FINISH!", GOLD, 14, ACCENT)
                ctext(H // 2 - 20, f"You came {ordinal(pl.rank)}", WHITE, 6)
            elif pl.finish_t is None and sim.race_t > 0 and sim.race_t < 150:
                ctext(H - 70, "Dodge the spinners and bots. Reach the golden crown!", CREAM, 3)
            if pl.finish_t is None:
                left = (110 * FPS - sim.race_t) / FPS
                if left < 15:
                    ctext(bar + 56, f"{int(left) + 1}", BLOS_L, 5)
        if sim.phase == "over":
            self.draw_results()

    def draw_results(self):
        sim, pl = self.sim, self.pl
        cx = W // 2
        top = 96
        pyxel.rect(cx - 380, top, 760, 520, S0)
        pyxel.rectb(cx - 380, top, 760, 520, BLOS_L)
        pyxel.rectb(cx - 374, top + 6, 748, 508, BLOS_D)
        ok = pl.finish_t is not None and pl.rank <= QUALIFY
        if ok:
            ctext(top + 28, "QUALIFIED!", GOLD, 7, ACCENT)
        else:
            ctext(top + 28, "ELIMINATED", BLOS_L, 7, S3)
        ctext(top + 100, f"Top {QUALIFY} of {len(sim.racers)} go through", CREAM, 3, None)
        for i, r in enumerate(sim.standings()):
            y = top + 148 + i * 48
            me = r.is_player
            if me:
                pyxel.rect(cx - 340, y - 6, 680, 42, BLOS_D)
            col = GOLD if i < QUALIFY else STONE_L
            text(cx - 320, y, f"{i + 1}", col, 4, None)
            pyxel.circ(cx - 230, y + 12, 12, BLACK)
            pyxel.circ(cx - 230, y + 12, 9, getattr(r.char, "tint", WHITE))
            text(cx - 200, y, r.name, WHITE if me else CREAM, 4, None)
            t = fmt(r.finish_t) if r.finish_t is not None else "DNF"
            text(cx + 150, y, t, col if r.finish_t is not None else S3, 4, None)
        ctext(top + 470, "R race again    T title    Q quit", CREAM, 3, None)
