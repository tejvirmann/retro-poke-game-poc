import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _common import *
import engine
from game import Game
from bot import install, ROUTE
init(1280, 720)
g = Game(); g.mode = "play"
bot = install(g)
log = []
for f in range(1800):
    bot.step(); g.update()
    if f % 30 == 0: log.append((f, round(g.px,1), round(g.py,1), round(g.pz,1), bot.i, g.collected))
    if g.mode == "win": print("WIN at frame", f, "coins", g.collected); break
    if g.deaths: print("DIED at frame", f, "wp", bot.i, (round(g.px,1), round(g.pz,1))); break
else:
    print("timeout wp", bot.i)
for l in log[-8:]: print(l)
