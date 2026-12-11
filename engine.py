"""Tiny software 3D engine for Pyxel: boxes -> quads -> painter's algorithm.

World space is left-handed: x right, y up, z forward. yaw=0 looks along +z.
"""
import math
import pyxel

W, H = 160, 120
FOCAL = 90.0

# Palette (hex) used by every scene.
PALETTE = [
    0x000000, 0xA8B8F8, 0x6EC6A8, 0x1A979B, 0xD1853F, 0x87484A, 0x2A3260, 0xD41C6A,
    0xF5C518, 0xC98A12, 0xF8F4E8, 0x8E9AB0, 0x4A5DA8, 0xF5C9A0, 0xE0902C, 0x6A3A2C,
]
BLACK, SKY, GRASS, GRASS_D, DIRT, DIRT_D, NAVY, PINK = range(8)
GOLD, GOLD_D, WHITE, GREY, BLUE, SKIN, ORANGE, BROWN = range(8, 16)

# (outward normal, corner signs)
_FACES = [
    ((1, 0, 0), [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)]),
    ((-1, 0, 0), [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)]),
    ((0, 1, 0), [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)]),
    ((0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)]),
    ((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]),
    ((0, 0, -1), [(-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)]),
]


def rot_y(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c)


def rot_x(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _len(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def box_faces(center, size, cols, xf=None, cell=2.5, bias=0.0):
    """Faces of a box. cols = (top, side_lit, side_dark). xf maps local->world
    and must also be usable on direction vectors (pass xf(v, is_dir))."""
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    out = []
    for n, corners in _FACES:
        pts = [(center[0] + hx * s[0], center[1] + hy * s[1], center[2] + hz * s[2]) for s in corners]
        nn = n
        if xf:
            pts = [xf(p, False) for p in pts]
            nn = xf(n, True)
        if nn[1] > 0.5:
            shaded = cols[0]
        elif nn[0] * -0.4 + nn[2] * 0.4 > 0:
            shaded = cols[1]
        else:
            shaded = cols[2]
        flat = cols[0] if nn[1] > 0.5 else cols[1]
        a, b, c, d = pts
        nu = max(1, math.ceil(_len(_sub(b, a)) / cell))
        nv = max(1, math.ceil(_len(_sub(d, a)) / cell))

        def P(u, v):
            return (
                a[0] + (b[0] - a[0]) * u + (d[0] - a[0]) * v,
                a[1] + (b[1] - a[1]) * u + (d[1] - a[1]) * v,
                a[2] + (b[2] - a[2]) * u + (d[2] - a[2]) * v,
            )

        for i in range(nu):
            for j in range(nv):
                u0, u1, v0, v1 = i / nu, (i + 1) / nu, j / nv, (j + 1) / nv
                q = (P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1))
                cen = P((u0 + u1) / 2, (v0 + v1) / 2)
                out.append((cen, nn, q, shaded, flat, bias))
    return out


class Camera:
    def __init__(self):
        self.x = self.y = self.z = 0.0
        self.yaw = 0.0
        self.pitch = 0.3

    def look_at(self, target, dist):
        cp = math.cos(self.pitch)
        self.x = target[0] - math.sin(self.yaw) * cp * dist
        self.y = target[1] + math.sin(self.pitch) * dist
        self.z = target[2] - math.cos(self.yaw) * cp * dist

    def to_cam(self, p):
        dx, dy, dz = p[0] - self.x, p[1] - self.y, p[2] - self.z
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        x1 = dx * cy - dz * sy
        z1 = dx * sy + dz * cy
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        y2 = dy * cp + z1 * sp
        z2 = -dy * sp + z1 * cp
        return x1, y2, z2

    def project(self, p):
        x, y, z = self.to_cam(p)
        if z < 0.3:
            return None
        k = FOCAL / z
        return (W / 2 + x * k, H / 2 - y * k, z)


def render(cam, faces, extras=(), shading=True, outline=False):
    """faces: list from box_faces. extras: (world_pos, bias, fn(sx, sy, scale))."""
    items = []
    cx, cy, cz = cam.x, cam.y, cam.z
    for cen, n, quad, c_sh, c_fl, bias in faces:
        if n[0] * (cen[0] - cx) + n[1] * (cen[1] - cy) + n[2] * (cen[2] - cz) >= 0:
            continue
        d = math.sqrt((cen[0] - cx) ** 2 + (cen[1] - cy) ** 2 + (cen[2] - cz) ** 2)
        items.append((d + bias, 0, quad, c_sh if shading else c_fl))
    for pos, bias, fn in extras:
        d = math.sqrt((pos[0] - cx) ** 2 + (pos[1] - cy) ** 2 + (pos[2] - cz) ** 2)
        items.append((d + bias, 1, pos, fn))
    items.sort(key=lambda it: -it[0])
    for _, kind, data, extra in items:
        if kind == 0:
            pts = [cam.project(v) for v in data]
            if None in pts:
                continue
            (x0, y0, _), (x1, y1, _), (x2, y2, _), (x3, y3, _) = pts
            pyxel.tri(x0, y0, x1, y1, x2, y2, extra)
            pyxel.tri(x0, y0, x2, y2, x3, y3, extra)
            if outline:
                pyxel.line(x0, y0, x1, y1, BLACK)
                pyxel.line(x1, y1, x2, y2, BLACK)
                pyxel.line(x2, y2, x3, y3, BLACK)
                pyxel.line(x3, y3, x0, y0, BLACK)
        else:
            p = cam.project(data)
            if p:
                extra(p[0], p[1], FOCAL / p[2])


def fill_polygon_flat(cam, pts, col):
    """Fan-fill a convex polygon given world points (all must be in front)."""
    pp = [cam.project(p) for p in pts]
    if None in pp:
        return
    for i in range(1, len(pp) - 1):
        pyxel.tri(pp[0][0], pp[0][1], pp[i][0], pp[i][1], pp[i + 1][0], pp[i + 1][1], col)


def lerp_angle(a, b, t):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return a + d * t
