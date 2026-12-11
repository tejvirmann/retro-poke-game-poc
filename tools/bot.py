"""A tiny waypoint bot that plays the level by faking keyboard input (used to record README GIFs)."""
import math
import pyxel

# (x, z, jump_when_within, kind) - kind 'w' walk, 'j' jump toward it
ROUTE = [
    (0, 3.2, 0, "w"),
    (0, 6.5, 2.3, "j"),
    (1.0, 9.6, 2.5, "j"),
    (1.6, 10.6, 0, "w"),
    (5.5, 11.2, 3.2, "j"),
    (7.2, 12.0, 0, "w"),
    (11.0, 13.2, 3.4, "j"),
    (11.4, 14.4, 0, "w"),
    (11.8, 19.6, 4.9, "j"),
    (10.8, 21.4, 0, "w"),
    (7.6, 24.6, 4.4, "j"),
    (6.0, 25.6, 0, "w"),
    (4.0, 25.6, 0, "w"),
    (1.5, 26.0, 0, "w"),
    (-0.3, 27.3, 0, "w"),
    (-3.6, 30.0, 3.9, "j"),
    (-4.0, 30.0, 0, "w"),
]


class Bot:
    def __init__(self, game):
        self.g = game
        self.i = 0
        self.held, self.pressed = set(), set()
        self.jumped = False
        self.air_t = 0

    def step(self):
        g = self.g
        self.pressed = set()
        self.held = set()
        if self.i >= len(ROUTE):
            return
        x, z, jd, kind = ROUTE[self.i]
        dx, dz = x - g.px, z - g.pz
        dist = math.hypot(dx, dz)
        want = math.atan2(dx, dz)
        err = (want - g.yaw + math.pi) % (2 * math.pi) - math.pi
        if err > 0.04:
            self.held.add(pyxel.KEY_RIGHT)
        elif err < -0.04:
            self.held.add(pyxel.KEY_LEFT)
        if abs(err) < 0.5:
            self.held.add(pyxel.KEY_UP)
        if kind == "j":
            if g.on_ground and not self.jumped and dist <= jd:
                self.pressed.add(pyxel.KEY_SPACE)
                self.jumped = True
            # double jump if we are dropping short of the target
            if self.jumped and not g.on_ground and g.vy < -0.05 and g.jumps == 1 and dist > 1.8:
                self.pressed.add(pyxel.KEY_SPACE)
            reached = self.jumped and g.on_ground and dist < 1.6
        else:
            reached = dist < 0.5
        if reached:
            self.i += 1
            self.jumped = False

    def btn(self, k):
        return k in self.held

    def btnp(self, k):
        return k in self.pressed


def install(game):
    b = Bot(game)
    pyxel.btn = b.btn
    pyxel.btnp = b.btnp
    return b
