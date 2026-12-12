<div align="center">

<img src="assets/banner.png" alt="Pink Sunset Isles: six voxel heroes on a floating island at sunset" width="100%">

# 🌅 Pink Sunset Isles

**A tiny 3D platformer for [Pyxel](https://github.com/kitao/pyxel), with a software 3D engine written from scratch.**
A bean race against NPC racers, six voxel heroes, floating islands, a pink sunset, and a 1280×720 native canvas that scales to a crisp 4K.

![python](https://img.shields.io/badge/python-3.10%2B-ffd34a?style=for-the-badge&logo=python&logoColor=2a1d55&labelColor=2a1d55)
![pyxel](https://img.shields.io/badge/engine-pyxel%203-ff3c78?style=for-the-badge&labelColor=2a1d55)
![render](https://img.shields.io/badge/render-1280×720%20→%204K-7fe0b8?style=for-the-badge&labelColor=2a1d55)
![characters](https://img.shields.io/badge/heroes-6-f0902c?style=for-the-badge&labelColor=2a1d55)
![made for fun](https://img.shields.io/badge/made%20for-fun-d63c82?style=for-the-badge&labelColor=2a1d55)

<img src="assets/gifs/race.gif" alt="Bean Race: the countdown, spinner bars, wobble tiles and bonk-bots" width="70%">

<sub>Bean Race, the default mode: countdown, spinner bars, wobble tiles and bonk-bots (an autoplayed run).</sub>

</div>

---

## 🏁 Bean Race (the default mode)

Sprint a floating sky obstacle course against five NPC beans. **Top 3 of 6 qualify.**

| Obstacle | What it does |
|:--|:--|
| 🌀 **Spinner bars** | Sweep the bridge and the gear garden. Jump them or get flung |
| 🟪 **Wobble tiles** | Shake, then drop a moment after anyone steps on them; they grow back |
| 🤖 **Bonk-bots** | NPC robots that patrol the lane and shove you off the edge |
| 🪜 **Sky steps and stairs** | Stepping stones, then a stair climb to the golden crown |

Fall off and you respawn at your last checkpoint. The NPC beans fall, get bonked and bump each other too.
It is single-player for now; the race rules live in `v5/race.py` (no rendering at all), so remote players can
plug in later as just another input source.

```bash
python v5/main.py     # title: Up/Down picks Bean Race or Explore, Left/Right picks your character
```

---

## ✨ What is this?

A for-fun proof of concept: a retro 3D platformer built on Pyxel. Pyxel has no 3D mesh renderer, so `engine.py`
is a small one: boxes become quads, quads get depth-sorted and drawn with `pyxel.tri`, and numpy does the heavy
lifting so the whole scene draws in about 10 ms.

- 🏁 **Bean Race** (default): obstacle course, NPC racers, spinners, wobble tiles, bonk-bots, checkpoints, results screen\n- 🌇 **Pink sunset world**: a smooth 4-colour dithered sky gradient, striped sun, cloud sea, stars, distant islands, birds, petals
- 🏝️ **Floating islands** with speckled dirt, grass, blossom trees, a cabin, fences, a plank bridge, lanterns and a waterfall
- 🫘🦌🦊🐰🐧🤖 **Six rigged voxel heroes** that share one animation rig (idle, walk, run, jump, eat)
- 🪙 21 spinning coins, double jump, coyote time, checkpoint flag, waving goal flag, dust and sparkle particles
- 🎵 Little chiptune sound effects and a looping background track
- 🖥️ **1280×720 native canvas**. On a 4K display it scales exactly 3×, so the pixels stay sharp

---

## 🎮 Meet the heroes

Pick one on the title screen with `←` `→`. All six use the same skeleton, so every animation works on every hero.\nThe NPC racers in Bean Race are recolours of the bean (Mochi, Waffle, Mint, Nugget, Plum).

<div align="center">

<img src="assets/sprites/lineup.png" alt="Lineup of the six heroes" width="90%">

</div>

| | Hero | Vibe | Walk cycle |
|:-:|:--|:--|:-:|
| 🫘 | **Pip** (bean) | Hot pink jellybean racer. Big eyes on the front only, stubby arms, chunky shoes | <img src="assets/gifs/pip_walk.gif" width="140"> |
| 🦌 | **Deer** | Gentle forest runner. Tall horns, big ears | <img src="assets/gifs/deer_walk.gif" width="140"> |
| 🦊 | **Fox** | Quick and clever. Bushy tail with a white tip | <img src="assets/gifs/fox_walk.gif" width="140"> |
| 🐰 | **Bunny** | Bouncy and bright. Long ears, blush cheeks | <img src="assets/gifs/bunny_walk.gif" width="140"> |
| 🐧 | **Penguin** | Waddles with style. Red scarf | <img src="assets/gifs/penguin_walk.gif" width="140"> |
| 🤖 | **Robot** | Beep boop, bounce. Glowing visor and chest screen | <img src="assets/gifs/robot_walk.gif" width="140"> |

<div align="center">

<img src="assets/gifs/lineup.gif" alt="All six heroes walking on a floating island while the camera orbits" width="80%">

</div>

### 🖼️ Sprite sheets

Each hero has a transparent-background sprite sheet: front, side, back, a 6-frame walk cycle and a jump pose.
They are rendered straight out of the engine by `tools/make_assets.py`.

<details>
<summary><b>🫘 Pip (bean)</b></summary>
<img src="assets/sprites/pip_sheet.png" alt="Pip sprite sheet">
</details>

<details>
<summary><b>🦌 Deer</b></summary>
<img src="assets/sprites/deer_sheet.png" alt="Deer sprite sheet">
</details>

<details>
<summary><b>🦊 Fox</b></summary>
<img src="assets/sprites/fox_sheet.png" alt="Fox sprite sheet">
</details>

<details>
<summary><b>🐰 Bunny</b></summary>
<img src="assets/sprites/bunny_sheet.png" alt="Bunny sprite sheet">
</details>

<details>
<summary><b>🐧 Penguin</b></summary>
<img src="assets/sprites/penguin_sheet.png" alt="Penguin sprite sheet">
</details>

<details>
<summary><b>🤖 Robot</b></summary>
<img src="assets/sprites/robot_sheet.png" alt="Robot sprite sheet">
</details>

Single front-view sprites are in [`assets/sprites/`](assets/sprites/) (`pip.png`, `deer.png`, `fox.png`, `bunny.png`, `penguin.png`, `robot.png`).

---

## 🚀 Run it

```bash
git clone <this repo> && cd retro-poke-game-poc
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python v5/main.py
```

> 💡 **For the 4K feel:** press `Alt`+`Enter` (`⌥`+`Enter` on macOS) for fullscreen. On a 3840×2160 display the
> 1280×720 canvas scales by exactly 3×, so nothing blurs.

### Controls

| Key | Action |
|:--|:--|
| `←` `→` | Turn (title screen: choose hero) |
| `↑` `↓` on title | Pick mode: Bean Race or Explore |
| `↑` / `↓` | Walk forward / back |
| `Shift` | Run |
| `Space` | Jump (press twice for a double jump) |
| `Tab` | Character viewer: `C` next hero, `1`–`5` walk / run / eat / idle / jump |
| `S` | Toggle shading |
| `0` | Toggle outlines |
| `M` | Mute music |
| `R` | Restart (race: race again) |
| `T` | Race: back to title |
| `Q` | Quit |

**Bean Race:** be one of the first three to reach the golden crown. **Explore mode:** collect coins and reach the pink flag on the last island.

---

## 🧠 How the engine works

```mermaid
flowchart LR
    A[Boxes<br/>voxel parts] --> B[Quads<br/>per-cell colour variation]
    B --> C[numpy: cull back faces,<br/>project, depth sort]
    C --> D[pyxel.tri<br/>painter's algorithm]
    E[Sky, decals,<br/>particles] --> D
    D --> F[1280x720 frame]
```

- **Everything is a box.** `box()` splits each face into small cells and gives each cell a colour (with random
  "speckle" variants). That gives the speckled dirt and the fuzzy fur.
- **numpy does the projection.** All faces live in big arrays. Back-face culling, projection, near/frustum rejection
  and depth sorting are vectorised. Only visible quads go through a Python loop into `pyxel.tri`.
- **Sprites in the world** (coins, grass blades, flowers, petals, shadows) are depth-sorted together with the faces.
- **The sky is 2D.** It is a smooth gradient (four colours blended with dithering), a striped sun, silhouettes and a cloud sea, all positioned
  from the camera yaw and pitch so they parallax as you turn.
- **A shared rig.** `characters.py` defines each hero as rigid groups (body, head, ears, tail, four limbs) with
  pivots. One `pose()` function animates any of them.
- **No face from behind.** Surface details such as eyes and patches only emit their outward faces (`keep=`), so
  nothing shows through the back of a head. This fixed a v2/v3 bug.

### Repo map

```
v5/                 the current game (1280×720): Bean Race + Explore
  main.py           entry point
  race.py           race rules, course data, obstacles, NPC racers (no rendering)
  racemode.py       race camera, HUD, results screen
  course.py         course visuals
  engine.py         numpy 3D: boxes, camera, depth-sorted renderer, palette
  characters.py     the six heroes + animation rig
  world.py          Explore-mode islands, trees, cabin, bridge, waterfall, coins
  sky.py            pink sunset backdrop
  fx.py             particles
  ui.py             pixel text helpers
  game.py           title screen, Explore mode, sound
v4/                 previous version (Explore only)
tools/              asset generators (sprites, banner, GIFs) and the playtest bot
assets/             generated sprites, banner and GIFs used by this README
v2/ v3/             earlier versions, kept for history (v1 is the loose files in the repo root)
replicate/          the Pyxel demo GIFs this started from
```

### Re-generate the README assets

```bash
python tools/make_assets.py   # sprites + banner  -> assets/
python tools/make_gifs.py     # gameplay, lineup, walk cycles -> assets/gifs/
python tools/bot_sim.py       # headless check that the bot can still finish the level
```

---

## 🕰️ Versions

| Version | What changed |
|:--|:--|
| **v1** | First prototype: a box-built penguin on a handful of islands, a voxel antelope viewer |
| **v2** | Pink sunset, trees, cabin, bridge, waterfall, particles, sound, title and win screens, numpy renderer |
| **v3** | 384×288 native canvas, finer terrain tiles, cleaner HUD |
| **v5** | **Bean Race** default mode (NPC racers, spinners, wobble tiles, bonk-bots), new bean hero, smooth 4-colour sky |
| **v4** | 1280×720 native (4K-ready), five characters, sprite sheets, character select, back-of-head fix |

## 🗺️ Ideas

- [ ] Enemies and hazards
- [ ] More islands and a second level
- [ ] Per-character abilities (fox dash, bunny high jump, penguin glide)
- [ ] Gamepad support

---

<div align="center">
<sub>Built with <a href="https://github.com/kitao/pyxel">Pyxel</a>. The two demo GIFs in <code>replicate/</code> come from the Pyxel README. 🌸</sub>
</div>
