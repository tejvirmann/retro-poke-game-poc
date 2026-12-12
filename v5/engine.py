"""numpy-accelerated software 3D for Pyxel (boxes -> quads -> painter's algorithm).

World: left-handed, x right, y up, z forward; yaw 0 looks along +z.
"""
import math
import numpy as np
import pyxel

W, H = 1280, 720   # native render size; scale 3x on a 4K display
K = W / 224.0       # pixel-size factor relative to the v2 layout
FOCAL = 0.62 * W

# ---- palette -------------------------------------------------------------
_P = """
1b0b3a 3a1456 6a1f7a a02a86 d63c82 f2607a ff8a75 ffb98a ffe0a8
fff2b0 ffd36b ff9a5a ff5f7a
ffc4b8 e8789a a8408a
8a3a8c 5a2670
7fe0b8 4fb59f 2a7f8a
d8708c a84870 6e2f5c 8c3a66
cbb8d8 9a88b8
c4784a 8a4a3a
2f8f86 1f6a7a
ff9ac2 ffd1e0 d9618f
ffd34a d99a2a
fff6ec 14081f 2a1d55
f0902c b85a28 ffd9b8 c9a0a8
ff3c78
6ab8ff bfe6ff 3f86d8
ffe48a
ff00ff
"""
_names = """S0 S1 S2 S3 S4 S5 S6 S7 S8
SUN0 SUN1 SUN2 SUN3
CL_L CL_M CL_D
M_FAR M_NEAR
GRASS_L GRASS_M GRASS_D
DIRT_L DIRT_M DIRT_D DIRT_X
STONE_L STONE_D
WOOD_L WOOD_D
LEAF_L LEAF_D
BLOS_L BLOS_W BLOS_D
GOLD GOLD_D
WHITE BLACK NAVY
ORANGE ORANGE_D CREAM CREAM_D
ACCENT
WATER WATER_L WATER_D
LAMP KEY""".split()
PALETTE = [int(h, 16) for h in _P.split()]
assert len(PALETTE) == len(_names), (len(PALETTE), len(_names))
globals().update({n: i for i, n in enumerate(_names)})
SKY_GRAD = [S0, S1, S2, S3, S4, S5, S6, S7, S8]


def install_palette():
    pyxel.colors[:] = PALETTE


# ---- geometry ------------------------------------------------------------
_FACES = [
    ((1, 0, 0), [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)]),
    ((-1, 0, 0), [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)]),
    ((0, 1, 0), [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)]),
    ((0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)]),
    ((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]),
    ((0, 0, -1), [(-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)]),
]


def rot_x_m(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y_m(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


class FaceSet:
    def __init__(self, Q=None, C=None, N=None, CS=None, CF=None, B=None):
        self.Q = np.zeros((0, 4, 3)) if Q is None else Q
        self.C = np.zeros((0, 3)) if C is None else C
        self.N = np.zeros((0, 3)) if N is None else N
        self.CS = np.zeros(0, int) if CS is None else CS
        self.CF = np.zeros(0, int) if CF is None else CF
        self.B = np.zeros(0) if B is None else B

    @staticmethod
    def concat(sets):
        sets = [s for s in sets if len(s.C)]
        if not sets:
            return FaceSet()
        return FaceSet(*(np.concatenate([getattr(s, k) for s in sets]) for k in ("Q", "C", "N", "CS", "CF", "B")))

    def moved(self, R=None, pivot=(0, 0, 0), t=(0, 0, 0)):
        pv, tt = np.asarray(pivot, float), np.asarray(t, float)
        if R is None:
            return FaceSet(self.Q + tt, self.C + tt, self.N, self.CS, self.CF, self.B)
        return FaceSet((self.Q - pv) @ R.T + pv + tt, (self.C - pv) @ R.T + pv + tt, self.N @ R.T, self.CS, self.CF, self.B)

    def __len__(self):
        return len(self.C)


def box(center, size, cols, cell=1.0, alt=None, p=0.0, seed=0, bias=0.0, skip=(), keep=None):
    """cols=(top, side_lit, side_dark); alt = same shape, picked per cell with prob p."""
    center = np.asarray(center, float)
    h = np.asarray(size, float) / 2
    rng = np.random.default_rng(seed)
    Qs, Ns, CSs, CFs = [], [], [], []
    for fi, (n, signs) in enumerate(_FACES):
        if fi in skip or (keep is not None and fi not in keep):
            continue
        a, b, c, d = np.array(signs, float) * h + center
        nu = max(1, math.ceil(np.linalg.norm(b - a) / cell - 1e-6))
        nv = max(1, math.ceil(np.linalg.norm(d - a) / cell - 1e-6))
        U, V = np.meshgrid(np.arange(nu) / nu, np.arange(nv) / nv, indexing="ij")
        p0 = a + U[..., None] * (b - a) + V[..., None] * (d - a)
        du, dv = (b - a) / nu, (d - a) / nv
        q = np.stack([p0, p0 + du, p0 + du + dv, p0 + dv], axis=2).reshape(-1, 4, 3)
        m = len(q)
        if n[1] > 0:
            k = 0
        elif n[0] * -0.4 + n[2] * 0.4 > 0:
            k = 1
        else:
            k = 2
        shaded = np.full(m, cols[k])
        flat = np.full(m, cols[0] if n[1] > 0 else cols[1])
        if alt is not None and p > 0:
            sel = rng.random(m) < p
            shaded[sel] = alt[k]
            flat[sel] = alt[0] if n[1] > 0 else alt[1]
        Qs.append(q)
        Ns.append(np.tile(np.array(n, float), (m, 1)))
        CSs.append(shaded)
        CFs.append(flat)
    Q = np.concatenate(Qs)
    return FaceSet(Q, Q.mean(1), np.concatenate(Ns), np.concatenate(CSs), np.concatenate(CFs), np.full(len(Q), bias))


def quad_face(corners, col, bias=0.0):
    """A single double-sided-ish flat quad (normal computed, facing up if ambiguous)."""
    Q = np.array([corners], float)
    n = np.cross(Q[0, 1] - Q[0, 0], Q[0, 3] - Q[0, 0])
    n = n / (np.linalg.norm(n) + 1e-9)
    return FaceSet(Q, Q.mean(1), n[None], np.array([col]), np.array([col]), np.array([bias]))


# ---- camera --------------------------------------------------------------
class Camera:
    def __init__(self):
        self.pos = np.zeros(3)
        self.yaw = 0.0
        self.pitch = 0.3

    def look_at(self, target, dist):
        cp = math.cos(self.pitch)
        t = np.asarray(target, float)
        self.pos = np.array([
            t[0] - math.sin(self.yaw) * cp * dist,
            t[1] + math.sin(self.pitch) * dist,
            t[2] - math.cos(self.yaw) * cp * dist,
        ])

    @property
    def M(self):
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        Y = np.array([[cy, 0, -sy], [0, 1, 0], [sy, 0, cy]])
        P = np.array([[1, 0, 0], [0, cp, sp], [0, -sp, cp]])
        return P @ Y

    def project(self, p):
        d = self.M @ (np.asarray(p, float) - self.pos)
        if d[2] < 0.3:
            return None
        k = FOCAL / d[2]
        return (W / 2 + d[0] * k, H / 2 - d[1] * k, d[2])

    def horizon_y(self):
        return H / 2 - FOCAL * math.tan(self.pitch)


# ---- renderer ------------------------------------------------------------
def render(cam, fs, extras, draw_extra, shading=True, outline=False, max_extra_dist=40.0):
    """fs: FaceSet. extras: float array (m,6): x,y,z,bias,kind,param.
    draw_extra(kind, param, sx, sy, scale, depth) is called in depth order, interleaved with faces."""
    M = cam.M
    cp = cam.pos
    rel = fs.C - cp
    vis = (fs.N * rel).sum(1) < 0
    Q = fs.Q[vis]
    Qc = (Q - cp) @ M.T
    z = Qc[..., 2]
    ok = z.min(1) > 0.3
    k = FOCAL / np.maximum(z, 0.3)
    sx = W / 2 + Qc[..., 0] * k
    sy = H / 2 - Qc[..., 1] * k
    ok &= ~((sx.max(1) < 0) | (sx.min(1) > W) | (sy.max(1) < 0) | (sy.min(1) > H))
    depth = np.linalg.norm(rel[vis], axis=1) + fs.B[vis]
    col = (fs.CS if shading else fs.CF)[vis]
    sel = np.nonzero(ok)[0]
    order = sel[np.argsort(-depth[sel])]
    SX, SY = sx[order].tolist(), sy[order].tolist()
    D, Cc = depth[order].tolist(), col[order].tolist()

    ex = []
    if extras is not None and len(extras):
        er = extras[:, :3] - cp
        ec = er @ M.T
        ed = np.linalg.norm(er, axis=1) + extras[:, 3]
        okx = (ec[:, 2] > 0.3) & (ed < max_extra_dist)
        kk = FOCAL / np.maximum(ec[:, 2], 0.3)
        ex_x = W / 2 + ec[:, 0] * kk
        ex_y = H / 2 - ec[:, 1] * kk
        okx &= (ex_x > -30) & (ex_x < W + 30) & (ex_y > -30) & (ex_y < H + 30)
        idx = np.nonzero(okx)[0]
        idx = idx[np.argsort(-ed[idx])]
        ex = list(zip(ed[idx].tolist(), extras[idx, 4].astype(int).tolist(), extras[idx, 5].tolist(),
                      ex_x[idx].tolist(), ex_y[idx].tolist(), kk[idx].tolist()))
    ei, en = 0, len(ex)
    tri = pyxel.tri
    for i in range(len(D)):
        d = D[i]
        while ei < en and ex[ei][0] > d:
            e = ex[ei]
            draw_extra(e[1], e[2], e[3], e[4], e[5], e[0])
            ei += 1
        a, b = SX[i], SY[i]
        c = Cc[i]
        tri(a[0], b[0], a[1], b[1], a[2], b[2], c)
        tri(a[0], b[0], a[2], b[2], a[3], b[3], c)
        if outline:
            for j in range(4):
                pyxel.line(a[j], b[j], a[(j + 1) % 4], b[(j + 1) % 4], BLACK)
    while ei < en:
        e = ex[ei]
        draw_extra(e[1], e[2], e[3], e[4], e[5], e[0])
        ei += 1


def lerp_angle(a, b, t):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return a + d * t
