"""Race simulation: pure Python, no rendering, no Pyxel.

Everything that decides who wins lives here (movement, obstacles, tiles, NPC bots, checkpoints,
finish order). The renderer only *reads* this state. That split is on purpose: later the same
`RaceSim.step(inputs)` can run on a server and every player just sends an `Input`.
"""
import math
import random
from collections import namedtuple

GRAV, JUMP, WALK, TURN = 0.022, 0.34, 0.15, 0.065
FPS = 30
Input = namedtuple("Input", "turn fwd run jump spd", defaults=(0, 0, False, False, 1.0))
NOINPUT = Input()

COUNTDOWN = 3 * FPS + 20          # 3, 2, 1, GO
TIME_LIMIT = 110 * FPS
QUALIFY = 3                        # top N finishers qualify
END_GRACE = 5 * FPS                # race closes this long after the player finishes


# --------------------------------------------------------------------------- course data
class Course:
    """Hand-built obstacle course along +z. All solids are AABBs (x0, y0, z0, x1, y1, z1)."""

    def __init__(self):
        P = []                      # island platforms (also solid)
        P.append((-7, -6, -8, 7, 0, 6))              # start pad
        P.append((-4, -6, 6, 4, 0, 34))              # spinner bridge
        P.append((-6, -6, 53, 6, 0, 62))             # rest stop (checkpoint)
        P.append((-6, -6, 62, 6, 0, 84))             # bonk-bot lane
        self.stones = []                              # sky steps
        for i, (x, z) in enumerate([(0, 88), (3, 93), (0, 98), (-3, 103), (0, 108), (3, 113)]):
            self.stones.append((x - 1.6, -6, z - 1.6, x + 1.6, 0.5 + 0.85 * i, z + 1.6))
        P += self.stones
        P.append((-7, -6, 117, 7, 5.2, 135))         # gear garden
        self.stairs = []
        for k in range(1, 7):
            self.stairs.append((-4, -6, 135 + 2.4 * (k - 1), 4, 5.2 + 0.45 * k, 135 + 2.4 * k))
        P += self.stairs
        P.append((-5, -6, 149.4, 5, 8.35, 160))      # crown platform
        self.platforms = P
        self.solids = [tuple(map(float, b)) for b in P]
        # spinner bars: cx, cz, top y, half length, angular speed (rad/frame), phase
        self.spinners = [
            dict(cx=0.0, cz=14.0, y=0.0, L=3.9, w=0.045, ph=0.0),
            dict(cx=0.0, cz=26.0, y=0.0, L=3.9, w=-0.055, ph=1.2),
            dict(cx=-3.6, cz=124.0, y=5.2, L=3.3, w=0.05, ph=0.0),
            dict(cx=3.6, cz=124.0, y=5.2, L=3.3, w=-0.05, ph=0.0),
            dict(cx=-3.6, cz=130.0, y=5.2, L=3.3, w=-0.06, ph=1.0),
            dict(cx=3.6, cz=130.0, y=5.2, L=3.3, w=0.06, ph=1.0),
        ]
        for s in self.spinners:   # the centre post is solid so you cannot just stand in the middle
            self.solids.append((s["cx"] - 0.3, s["y"] - 1.0, s["cz"] - 0.3, s["cx"] + 0.3, s["y"] + 1.3, s["cz"] + 0.3))
        # wobble tiles: cx, cz, top, size  (a few holes on purpose)
        self.tiles = []
        holes = {(1, 0), (2, 2), (3, 1), (4, 0)}
        for r in range(5):
            for c in range(3):
                if (r, c) not in holes:
                    self.tiles.append(dict(cx=(c - 1) * 2.7, cz=38.0 + r * 2.7, top=0.0, size=2.4))
        # patrol bots: centre x, z, amplitude, speed, phase
        self.bots = [
            dict(cx=0.0, cz=67.0, amp=4.4, w=0.05, ph=0.0, y=0.0),
            dict(cx=0.0, cz=73.0, amp=4.4, w=0.06, ph=2.1, y=0.0),
            dict(cx=0.0, cz=79.0, amp=4.4, w=0.045, ph=4.0, y=0.0),
        ]
        # checkpoints (x, y, z); respawn point is the last one reached
        self.checkpoints = [(0, 0, -3), (0, 0, 31.5), (0, 0, 57), (0, 0.5, 88), (0, 5.2, 119.5)]
        self.finish = (0.0, 8.35, 154.5)
        self.slots = [(x, z) for z in (-5.0, -2.0) for x in (-4.5, -1.5, 1.5, 4.5)]


# --------------------------------------------------------------------------- racers
class Racer:
    def __init__(self, name, char, idx, is_player=False):
        self.name, self.char, self.idx, self.is_player = name, char, idx, is_player
        self.hw, self.ph = char.hw, char.ph
        self.x = self.y = self.z = 0.0
        self.yaw = 0.0
        self.vy = 0.0
        self.kx = self.kz = 0.0
        self.on_ground = False
        self.jumps = 2
        self.coyote = 0
        self.stun = 0
        self.bonk_cd = 0
        self.moving = self.running = False
        self.cp = 0
        self.falls = 0
        self.finish_t = None
        self.rank = None


class RaceSim:
    def __init__(self, course, chars, player_char, seed=7, n_ai=5):
        self.c = course
        self.rng = random.Random(seed)
        self.t = 0                    # frames since the sim started
        self.phase = "countdown"      # countdown | race | over
        self.race_t = 0
        self.events = []
        self.racers = [Racer("YOU", player_char, 0, True)]
        for i in range(n_ai):
            self.racers.append(Racer(chars[i].name.upper(), chars[i], i + 1))
        slots = list(course.slots)
        self.rng.shuffle(slots)
        for r, (sx, sz) in zip(self.racers, slots):
            r.x, r.z, r.y = sx, sz, 0.0
            r.yaw = 0.0
        self.tile_state = [dict(state="idle", timer=0, y=0.0, vy=0.0) for _ in course.tiles]
        self.bots = [dict(b, x=b["cx"], dx=0.0) for b in course.bots]
        self.ai = {r.idx: AIBrain(r, self.rng, i) for i, r in enumerate(self.racers[1:])}
        self.finished = []

    # ------------------------------------------------------------ geometry helpers
    def live_solids(self):
        out = list(self.c.solids)
        for t, st in zip(self.c.tiles, self.tile_state):
            if st["state"] in ("idle", "shake"):
                h = t["size"] / 2
                out.append((t["cx"] - h, t["top"] - 0.6, t["cz"] - h, t["cx"] + h, t["top"], t["cz"] + h))
        return out

    def ground_at(self, x, z, y, solids=None):
        """Highest walkable top below y + 0.7 at (x, z), or None (void)."""
        best = None
        for b in (solids or self.live_solids()):
            if b[0] < x < b[3] and b[2] < z < b[5] and b[4] <= y + 0.7 and (best is None or b[4] > best):
                best = b[4]
        return best

    def bar_ends(self, s):
        a = s["ph"] + s["w"] * self.t
        return s["cx"] + s["L"] * math.cos(a), s["cz"] - s["L"] * math.sin(a), s["cx"] - s["L"] * math.cos(a), s["cz"] + s["L"] * math.sin(a)

    # ------------------------------------------------------------ main step
    def step(self, player_input):
        self.t += 1
        self.events = []
        if self.phase == "countdown" and self.t >= COUNTDOWN:
            self.phase = "race"
            self.events.append(("go", None))
        if self.phase == "race":
            self.race_t += 1
        for b in self.bots:
            nx = b["cx"] + b["amp"] * math.sin(b["w"] * self.t + b["ph"])
            b["dx"] = nx - b["x"]
            b["x"] = nx
        solids = self.live_solids()
        for r in self.racers:
            inp = player_input if r.is_player else (self.ai[r.idx].think(self, solids) if self.phase == "race" else NOINPUT)
            self.move(r, inp, solids)
        self.collide_obstacles()
        self.collide_racers()
        self.update_tiles()
        self.update_progress()
        return self.events

    def hit(self, r, x, y, z, solids):
        for b in solids:
            if x + r.hw > b[0] and x - r.hw < b[3] and y + r.ph > b[1] and y < b[4] and z + r.hw > b[2] and z - r.hw < b[5]:
                return b
        return None

    def move(self, r, inp, solids):
        locked = self.phase != "race" or r.finish_t is not None
        if locked:
            inp = NOINPUT
        if r.stun > 0:
            r.stun -= 1
            inp = NOINPUT
        r.bonk_cd = max(0, r.bonk_cd - 1)
        r.yaw += TURN * inp.turn
        sp = 0.0
        if inp.fwd > 0:
            sp = WALK * inp.spd * (1.35 if inp.run else 1.0)
        elif inp.fwd < 0:
            sp = -WALK * 0.6
        r.moving = sp != 0
        r.running = inp.run and r.moving
        dx = math.sin(r.yaw) * sp + r.kx
        dz = math.cos(r.yaw) * sp + r.kz
        r.kx *= 0.86
        r.kz *= 0.86
        r.coyote = 6 if r.on_ground else max(0, r.coyote - 1)
        if inp.jump and (r.coyote > 0 or r.jumps > 0):
            double = not (r.coyote > 0 and r.jumps == 2)
            self.events.append(("jump", r, double))
            r.vy = JUMP
            r.jumps = max(0, r.jumps - 1) if r.coyote == 0 else 1
            r.coyote = 0
        r.x += dx
        b = self.hit(r, r.x, r.y, r.z, solids)
        if b:
            r.x = b[0] - r.hw - 1e-4 if dx > 0 else b[3] + r.hw + 1e-4
            r.kx = 0
        r.z += dz
        b = self.hit(r, r.x, r.y, r.z, solids)
        if b:
            r.z = b[2] - r.hw - 1e-4 if dz > 0 else b[5] + r.hw + 1e-4
            r.kz = 0
        v0 = r.vy
        r.vy = max(-0.6, r.vy - GRAV)
        r.y += r.vy
        was = r.on_ground
        r.on_ground = False
        b = self.hit(r, r.x, r.y, r.z, solids)
        if b:
            if r.vy < 0:
                r.y = b[4]
                r.on_ground = True
                r.jumps = 2
                if v0 < -0.2:
                    self.events.append(("land", r))
            else:
                r.y = b[1] - r.ph - 1e-4
            r.vy = 0
        if r.y < -14:
            self.respawn(r)

    def respawn(self, r):
        cp = self.c.checkpoints[r.cp]
        r.falls += 1
        off = ((r.idx % 4) - 1.5) * 1.1 if r.cp else 0
        r.x, r.y, r.z = cp[0] + off, cp[1] + 0.05, cp[2] + (r.idx // 4) * -1.0
        r.vy = r.kx = r.kz = 0.0
        r.yaw = 0.0
        r.stun = 0
        r.on_ground = False
        r.jumps = 2
        self.events.append(("fall", r))

    # ------------------------------------------------------------ obstacles
    def knock(self, r, nx, nz, power, stun=12):
        n = math.hypot(nx, nz) or 1.0
        r.kx, r.kz = nx / n * power, nz / n * power
        r.vy = max(r.vy, 0.18)
        r.stun = stun
        if r.bonk_cd == 0:
            self.events.append(("bonk", r))
        r.bonk_cd = 14

    def collide_obstacles(self):
        for r in self.racers:
            if r.finish_t is not None:
                continue
            for s in self.c.spinners:
                if not (r.y < s["y"] + 0.85 and r.y + r.ph > s["y"]):
                    continue
                x0, z0, x1, z1 = self.bar_ends(s)
                vx, vz = x1 - x0, z1 - z0
                u = max(0.0, min(1.0, ((r.x - x0) * vx + (r.z - z0) * vz) / (vx * vx + vz * vz)))
                px, pz = x0 + vx * u, z0 + vz * u
                d = math.hypot(r.x - px, r.z - pz)
                if d < r.hw + 0.22 and r.bonk_cd == 0:
                    nx, nz = (r.x - px, r.z - pz) if d > 1e-3 else (-vz, vx)
                    self.knock(r, nx, nz, 0.5)
            for b in self.bots:
                if r.y < b["y"] + 1.5 and r.y + r.ph > b["y"] and math.hypot(r.x - b["x"], r.z - b["cz"]) < r.hw + 0.65 and r.bonk_cd == 0:
                    self.knock(r, r.x - b["x"] + b["dx"] * 6, r.z - b["cz"], 0.55, 16)

    def collide_racers(self):
        rs = self.racers
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                a, b = rs[i], rs[j]
                if abs(a.y - b.y) > 1.2:
                    continue
                dx, dz = b.x - a.x, b.z - a.z
                d = math.hypot(dx, dz)
                lim = a.hw + b.hw
                if 1e-4 < d < lim:
                    push = (lim - d) / 2
                    nx, nz = dx / d, dz / d
                    for r, sgn in ((a, -1), (b, 1)):
                        r.kx += sgn * nx * push * 0.5
                        r.kz += sgn * nz * push * 0.5
                        r.x += sgn * nx * push * 0.4
                        r.z += sgn * nz * push * 0.4

    def update_tiles(self):
        for t, st in zip(self.c.tiles, self.tile_state):
            h = t["size"] / 2
            if st["state"] == "idle":
                for r in self.racers:
                    if r.on_ground and abs(r.y - t["top"]) < 0.1 and abs(r.x - t["cx"]) < h + r.hw * 0.5 and abs(r.z - t["cz"]) < h + r.hw * 0.5:
                        st["state"], st["timer"] = "shake", 22
                        break
            elif st["state"] == "shake":
                st["timer"] -= 1
                if st["timer"] <= 0:
                    st["state"], st["timer"], st["vy"], st["y"] = "fall", 70, 0.0, 0.0
            elif st["state"] == "fall":
                st["vy"] = max(-0.5, st["vy"] - 0.03)
                st["y"] += st["vy"]
                st["timer"] -= 1
                if st["timer"] <= 0:
                    st["state"], st["timer"] = "gone", 150
            elif st["state"] == "gone":
                st["timer"] -= 1
                if st["timer"] <= 0:
                    st["state"], st["y"] = "idle", 0.0

    # ------------------------------------------------------------ progress
    def update_progress(self):
        for r in self.racers:
            for i in range(r.cp + 1, len(self.c.checkpoints)):
                cp = self.c.checkpoints[i]
                if r.on_ground and r.z >= cp[2] and abs(r.y - cp[1]) < 1.2:
                    r.cp = i
                    self.events.append(("checkpoint", r))
            f = self.c.finish
            if r.finish_t is None and self.phase == "race" and math.hypot(r.x - f[0], r.z - f[2]) < 2.6 and abs(r.y - f[1]) < 1.5:
                r.finish_t = self.race_t
                self.finished.append(r)
                r.rank = len(self.finished)
                self.events.append(("finish", r))
        if self.phase == "race":
            pl = self.racers[0]
            done = all(r.finish_t is not None for r in self.racers)
            late = pl.finish_t is not None and self.race_t - pl.finish_t > END_GRACE
            if done or late or self.race_t >= TIME_LIMIT:
                self.phase = "over"
                self.events.append(("over", None))

    def standings(self):
        """Finished racers by finish time, then everyone else by distance along the course."""
        fin = sorted([r for r in self.racers if r.finish_t is not None], key=lambda r: r.finish_t)
        rest = sorted([r for r in self.racers if r.finish_t is None], key=lambda r: -(r.z + r.y * 0.5))
        return fin + rest

    def place(self, r):
        return self.standings().index(r) + 1


# --------------------------------------------------------------------------- NPC racers
ROUTE = [(0, 4), (0, 9), (0, 32), (0, 36.5), (0, 40), (0, 46), (0, 51.5), (0, 58), (0, 63), (0, 85),
         (0, 88), (3, 93), (0, 98), (-3, 103), (0, 108), (3, 113), (0, 117.5), (0, 122), (0, 134),
         (0, 140), (0, 148), (0, 154.5)]


class AIBrain:
    """A not-very-clever racer: follows the route, hops gaps and bars, sometimes bungles it."""

    def __init__(self, racer, rng, i):
        self.r = racer
        self.rng = rng
        self.skill = rng.uniform(0.55, 0.9)
        self.spd = rng.uniform(0.86, 1.0)
        self.lane = rng.choice((-1, 1)) * rng.uniform(1.3, 3.0)
        self.wp = 0
        self.stuck = 0
        self.last = (racer.x, racer.z)
        self.cool = 0
        self.react = rng.randint(0, 20)

    def target(self):
        x, z = ROUTE[self.wp]
        return x + (self.lane if 9 <= z <= 36 or 119 <= z <= 134 else 0.0), z

    def think(self, sim, solids):
        r = self.r
        self.cool = max(0, self.cool - 1)
        # pick the first waypoint still ahead of us (also handles respawns sending us back)
        if self.wp >= len(ROUTE):
            self.wp = len(ROUTE) - 1
        while self.wp + 1 < len(ROUTE) and ROUTE[self.wp][1] < r.z + 0.8:
            self.wp += 1
        while self.wp > 0 and ROUTE[self.wp - 1][1] > r.z + 6:
            self.wp -= 1
        tx, tz = self.target()
        dx, dz = tx - r.x, tz - r.z
        want = math.atan2(dx, dz)
        diff = (want - r.yaw + math.pi) % (2 * math.pi) - math.pi
        turn = 0 if abs(diff) < 0.05 else (1 if diff > 0 else -1)
        fwd = 1 if abs(diff) < 1.1 else 0
        jump = False
        fx, fz = math.sin(r.yaw), math.cos(r.yaw)
        if r.on_ground and self.cool == 0:
            ahead = sim.ground_at(r.x + fx * 1.5, r.z + fz * 1.5, r.y, solids)
            high = sim.ground_at(r.x + fx * 1.2, r.z + fz * 1.2, r.y + 1.2, solids)
            if ahead is None or (high is not None and high > r.y + 0.2):
                jump = True
            for s in sim.c.spinners:
                x0, z0, x1, z1 = sim.bar_ends(s)
                if s["y"] - 1 < r.y < s["y"] + 0.3 and abs(r.z - s["cz"]) < 2.8:
                    vx, vz = x1 - x0, z1 - z0
                    px, pz = r.x + fx * 1.4, r.z + fz * 1.4
                    u = max(0.0, min(1.0, ((px - x0) * vx + (pz - z0) * vz) / (vx * vx + vz * vz)))
                    if math.hypot(px - (x0 + vx * u), pz - (z0 + vz * u)) < 1.5 and self.rng.random() < self.skill:
                        jump = True
            for b in sim.bots:
                if abs(r.z - b["cz"]) < 2.2 and abs(r.x + fx * 2 - b["x"]) < 2.4 and self.rng.random() < self.skill:
                    jump = True
        elif not r.on_ground and r.jumps > 0 and r.vy < -0.12 and self.cool == 0:
            ahead = sim.ground_at(r.x + fx * 1.0, r.z + fz * 1.0, r.y - 1.2, solids)
            if ahead is None and r.y < ROUTE_Y_HINT(r.z) + 0.2 and self.rng.random() < self.skill:
                jump = True
        if jump:
            self.cool = 12
        # un-stick
        self.stuck = self.stuck + 1 if math.hypot(r.x - self.last[0], r.z - self.last[1]) < 0.03 else 0
        self.last = (r.x, r.z)
        if self.stuck > 40:
            jump, turn = True, self.rng.choice((-1, 1))
            self.stuck = 0
        return Input(turn, fwd, self.skill > 0.6, jump, self.spd)


def ROUTE_Y_HINT(z):
    """Rough walkable height at z (used by NPCs to decide whether a double jump could still help)."""
    if z < 85:
        return 0.0
    if z < 116:
        return 0.5 + 0.85 * max(0, min(5, (z - 88) / 5))
    return 5.2
