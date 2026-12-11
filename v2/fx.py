"""Particles: ambient petals, dust, coin sparkles, floating text."""
import math
import random
import numpy as np

K_GRASS, K_FLOWER, K_COIN, K_SPARK, K_CLOUD, K_PETAL, K_DUST, K_GLOW, K_STREAK, K_RIPPLE, K_SHADOW, K_TEXT, K_MIST = range(13)


class FX:
    def __init__(self):
        self.rng = random.Random(5)
        self.petals = [[self.rng.uniform(-14, 14), self.rng.uniform(-2, 12), self.rng.uniform(-14, 14),
                        self.rng.uniform(0, 6.28), self.rng.choice((0, 1, 2))] for _ in range(70)]
        self.bits = []   # [x,y,z,vx,vy,vz,life,kind,param]
        self.texts = []  # [x,y,z,life,str]

    def burst(self, pos, n, kind, param, speed=0.12, up=0.15, life=22):
        for _ in range(n):
            a = self.rng.uniform(0, 6.283)
            s = self.rng.uniform(0.3, 1.0) * speed
            self.bits.append([pos[0], pos[1], pos[2], math.cos(a) * s, up * self.rng.uniform(0.3, 1.0), math.sin(a) * s,
                              life + self.rng.randint(-6, 6), kind, param])

    def text(self, pos, s):
        self.texts.append([pos[0], pos[1], pos[2], 30, s])

    def update(self, center, t):
        for p in self.petals:
            p[1] -= 0.03
            p[0] += math.sin(t * 0.03 + p[3]) * 0.02 + 0.015
            p[2] += math.cos(t * 0.027 + p[3]) * 0.02
            # keep near the player (wrap)
            for i, c in ((0, center[0]), (1, center[1] + 4), (2, center[2])):
                half = 14 if i != 1 else 8
                if p[i] - c > half:
                    p[i] -= 2 * half
                elif p[i] - c < -half:
                    p[i] += 2 * half
        for b in self.bits:
            b[0] += b[3]; b[1] += b[4]; b[2] += b[5]
            b[4] -= 0.012
            b[6] -= 1
        self.bits = [b for b in self.bits if b[6] > 0]
        for tx in self.texts:
            tx[1] += 0.05
            tx[3] -= 1
        self.texts = [x for x in self.texts if x[3] > 0]

    def rows(self):
        out = []
        for p in self.petals:
            out.append((p[0], p[1], p[2], 0.0, K_PETAL, p[4]))
        for b in self.bits:
            out.append((b[0], b[1], b[2], -0.5, b[7], b[8] + b[6] * 0.01))
        return out
