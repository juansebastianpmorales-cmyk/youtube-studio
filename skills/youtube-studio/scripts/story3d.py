"""Look "story": the story itself acted out in a 3D world by 2D cut-out characters; the narrator
is only a voice (no presenter on screen).

A small software 3D renderer (numpy + PIL, no GPU):
  - sky and ground ray-cast per pixel at half resolution (animated sea with sun glints, grass,
    sand, snow, street, wooden floor, lunar soil, sea bed), clouds, stars, fog to the horizon;
    interiors ("room", "prison") are ray-cast boxes with walls and a window;
  - low-poly flat-shaded 3D models with cartoon outlines (ship, tug, boat, house, buildings,
    tower, tank, plane, rocket, train, trees, island, iceberg, furniture...), clipped at the
    water line so ships float and can sink;
  - 2D characters standing in the world as billboards (people with outfits and poses that can
    walk along a path; any emoji as an animal or object), with ground shadows;
  - a moving camera per scene (push, orbit, pan, crane, low, follow...) and effects
    (explosion, lightning, rain, snow, bubbles, smoke, shake, flash).

Storyboard: "look": "story" and on each scene a "story" block:

  "story": {
    "set": "sea",                       sea | sea_night | storm | city | city_night | street | field | wheat | forest | forest_storm | desert | snow |
                                        room | prison | night | underwater | space | moon | forest | beach | station
    "props":  [{"m": "ship", "at": [0, 0, 6], "yaw": 30, "scale": 1,
                "sink": [0.5, 1.0], "move": {"to": [x, y, z], "at": 0.2, "dur": 0.6}, "rock": 1, "pop": 0.3}],
    "actors": [{"who": "sailor", "at": [-1, 0, 2], "pose": "wave", "face": "right",   ("on": 0 = stand on props[0], "at" is then an offset)
                "walk": {"to": [1, 0, 2], "at": 0.1, "dur": 0.6}},
               {"emoji": "🐕", "at": [0.5, 0, 2], "size": 0.6, "hop": true}],
    "shot": "push" | "orbit" | "pan" | "crane" | "low" | "wide" | "follow" | "drop",
    "look": [x, y, z], "dist": 9, "height": 2.5, "angle": 20,        (optional camera tuning)
    "fx": [{"type": "explosion", "at": 0.4, "pos": [x, y, z]}, {"type": "rain"}, {"type": "lightning", "at": 0.3}],
    "label": "Boston, 1919",            small chip at the top (place / date)
    "big": {"text": "38 min", "sub": "duró la guerra", "at": 0.3}    big pop-in number/text
  }

People ("who"): man, woman, kid, girl, oldman, oldwoman, sailor, captain, cook, soldier, officer, pilot,
stewardess, nurse, doctor, scientist, astronaut, fisherman, prisoner, guard, noble, emperor, farmer,
student, teacher, diver, ranger, businessman, chef. Poses: idle, walk, wave, point, cheer, shock,
think, shrug, sit, lie, swim, fall. Extra keys: "shirt", "hair", "skin" ("#rrggbb"), "scale".
Models ("m"): ship, liner, tug, boat, lifeboat, raft, warship, house, building, tower, palace, castle,
tank, plane, smallplane, rocket, lander, train, car, carriage, tree, palm, pine, rock, iceberg, island, mountain,
table, bed, chair, desk, bench, crate, barrel, cannon, statue, bars, lamp, sign, station, wall, globe.
"""
import math, os, random, colorsys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import motion as mo

INK = (28, 26, 46)
BASE = "."     # folder of the storyboard: {"image": ...} actors are looked up there

def _hex(c, dflt):
    if not c: return dflt
    if isinstance(c, (list, tuple)): return tuple(c)
    c = c.lstrip("#"); c = "".join(ch * 2 for ch in c) if len(c) == 3 else c; return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))

def _norm(v):
    v = np.asarray(v, np.float64); n = np.linalg.norm(v); return v / n if n > 1e-9 else v

# ================================================================== camera
class Cam:
    def __init__(self, pos, look, f, W, H):
        self.p = np.asarray(pos, np.float64); self.f, self.W, self.H = f, W, H
        fw = _norm(np.asarray(look, np.float64) - self.p)
        r = _norm(np.array([fw[2], 0.0, -fw[0]])) if abs(fw[0]) + abs(fw[2]) > 1e-6 else np.array([1.0, 0, 0])
        u = np.cross(fw, r)
        self.fw, self.r, self.u = fw, r, u

    def to_cam(self, P):
        d = np.asarray(P, np.float64) - self.p
        return float(d @ self.r), float(d @ self.u), float(d @ self.fw)

    def proj(self, P):
        x, y, z = self.to_cam(P)
        if z < 0.08: return None
        return self.W / 2 + self.f * x / z, self.H / 2 - self.f * y / z, z

# ================================================================== sets
SETS = {
    # sky top, sky horizon, ground kind, ground color, fog, sun dir, light tint, ambient
    "sea":        dict(sky=((70, 140, 225), (200, 228, 250)), ground="water", gcol=(30, 110, 190), sun=(-0.4, 0.55, 0.75), amb=0.55),
    "beach":      dict(sky=((80, 150, 230), (210, 235, 252)), ground="beach", gcol=(232, 205, 150), sun=(-0.4, 0.6, 0.7), amb=0.55),
    "sea_night":  dict(sky=((6, 10, 30), (30, 45, 85)), ground="water", gcol=(12, 30, 60), sun=(0.3, 0.5, 0.8), amb=0.35, stars=True, moon=True, tint=(0.62, 0.7, 0.95)),
    "storm":      dict(sky=((45, 52, 66), (110, 118, 130)), ground="water", gcol=(40, 70, 95), sun=(0.2, 0.7, 0.6), amb=0.5, waves=2.2, clouds=0.9, tint=(0.75, 0.8, 0.88)),
    "city":       dict(sky=((90, 160, 235), (215, 232, 250)), ground="street", gcol=(80, 82, 90), sun=(-0.5, 0.65, 0.55), amb=0.55),
    "street":     dict(sky=((90, 160, 235), (215, 232, 250)), ground="street", gcol=(80, 82, 90), sun=(-0.5, 0.65, 0.55), amb=0.55),
    "city_night": dict(sky=((10, 12, 35), (55, 45, 80)), ground="street", gcol=(45, 45, 55), sun=(0.4, 0.6, 0.6), amb=0.4, stars=True, tint=(0.62, 0.66, 0.9), lit=True),
    "field":      dict(sky=((85, 160, 240), (205, 232, 252)), ground="grass", gcol=(96, 168, 70), sun=(-0.45, 0.65, 0.6), amb=0.55),
    "forest":     dict(sky=((85, 160, 240), (205, 232, 252)), ground="grass", gcol=(70, 140, 60), sun=(-0.45, 0.65, 0.6), amb=0.5, trees=True),
    "forest_storm": dict(sky=((45, 52, 66), (110, 118, 130)), ground="grass", gcol=(55, 100, 55), sun=(0.2, 0.7, 0.6), amb=0.5, clouds=0.9, trees=True, tint=(0.75, 0.8, 0.88)),
    "wheat":      dict(sky=((85, 160, 240), (215, 235, 252)), ground="grass", gcol=(214, 182, 90), sun=(-0.45, 0.65, 0.6), amb=0.6),
    "desert":     dict(sky=((90, 165, 240), (250, 225, 185)), ground="sand", gcol=(226, 186, 120), sun=(-0.3, 0.7, 0.6), amb=0.6),
    "snow":       dict(sky=((120, 165, 220), (225, 236, 248)), ground="snow", gcol=(236, 242, 250), sun=(-0.4, 0.45, 0.8), amb=0.65),
    "night":      dict(sky=((6, 8, 28), (40, 40, 80)), ground="grass", gcol=(30, 55, 45), sun=(0.4, 0.6, 0.6), amb=0.38, stars=True, moon=True, tint=(0.6, 0.66, 0.92)),
    "station":    dict(sky=((250, 175, 110), (255, 220, 170)), ground="plaza", gcol=(120, 115, 110), sun=(-0.6, 0.35, 0.7), amb=0.55, tint=(1.0, 0.9, 0.82)),
    "underwater": dict(sky=((10, 50, 90), (30, 110, 150)), ground="seabed", gcol=(150, 140, 110), sun=(0.0, 1.0, 0.2), amb=0.5, fog=14, tint=(0.6, 0.85, 1.0), under=True),
    "space":      dict(sky=((2, 3, 10), (8, 10, 24)), ground=None, gcol=(0, 0, 0), sun=(-0.6, 0.4, 0.6), amb=0.35, stars=True),
    "moon":       dict(sky=((2, 3, 10), (6, 8, 18)), ground="moon", gcol=(140, 140, 145), sun=(-0.6, 0.45, 0.5), amb=0.4, stars=True, earth=True),
    "room":       dict(sky=None, ground="floor", gcol=(150, 98, 60), sun=(-0.4, 0.7, 0.5), amb=0.6, room=((236, 214, 176), (214, 190, 150))),
    "minimal":    dict(sky=None, ground="plain", gcol=(226, 208, 184), sun=(-0.4, 0.7, -0.5), amb=0.72, room=((246, 230, 208), (238, 220, 196)), minimal=True),
    "prison":     dict(sky=None, ground="concrete", gcol=(120, 120, 124), sun=(-0.3, 0.8, 0.4), amb=0.5, room=((132, 136, 142), (112, 116, 122)), tint=(0.85, 0.9, 1.0)),
    "lab":        dict(sky=None, ground="tiles", gcol=(220, 225, 230), sun=(-0.3, 0.8, 0.4), amb=0.7, room=((225, 236, 242), (200, 214, 224))),
}

_tex = {}
def _noise(n, seed, scale=24, oct=4):
    key = (n, seed, scale, oct)
    if key not in _tex:
        import globe3d
        _tex[key] = globe3d.fnoise(n, n, seed, oct, max(2, scale // 5)).astype(np.float32)
    return _tex[key]

# ================================================================== models (low-poly primitives)
def box(o, s, col):
    x0, y0, z0 = o; sx, sy, sz = s
    V = [(x0 + i * sx, y0 + j * sy, z0 + k * sz) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return [([V[i] for i in f], col) for f in F]

def cbox(c, s, col):   # centred box: c = centre of the bottom face
    return box((c[0] - s[0] / 2, c[1], c[2] - s[2] / 2), s, col)

def cyl(c, r, h, col, n=10, r2=None, cap=True, axis="y"):
    r2 = r if r2 is None else r2
    def P(a, rr, y):
        u, v = math.cos(a) * rr, math.sin(a) * rr
        if axis == "y": return (c[0] + u, c[1] + y, c[2] + v)
        if axis == "x": return (c[0] + y, c[1] + u, c[2] + v)
        return (c[0] + u, c[1] + v, c[2] + y)
    out = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        out.append(([P(a0, r, 0), P(a1, r, 0), P(a1, r2, h), P(a0, r2, h)], col))
    if cap:
        out.append(([P(2 * math.pi * i / n, r, 0) for i in range(n)], col))
        if r2 > 1e-3: out.append(([P(2 * math.pi * i / n, r2, h) for i in range(n)], col))
    return out

def cone(c, r, h, col, n=10):
    out = []
    top = (c[0], c[1] + h, c[2])
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        out.append(([(c[0] + math.cos(a0) * r, c[1], c[2] + math.sin(a0) * r), (c[0] + math.cos(a1) * r, c[1], c[2] + math.sin(a1) * r), top], col))
    out.append(([(c[0] + math.cos(2 * math.pi * i / n) * r, c[1], c[2] + math.sin(2 * math.pi * i / n) * r) for i in range(n)], col))
    return out

def blob(c, r, col, n=8, m=5, seed=1, squash=1.0, jag=0.25):
    rng = random.Random(seed); out = []
    def P(i, j):
        th = math.pi * j / m; ph = 2 * math.pi * i / n
        k = 1 + jag * (rng.random() - 0.5) if 0 < j < m else 1
        return (c[0] + r * math.sin(th) * math.cos(ph) * k, c[1] + r * squash * math.cos(th) * k, c[2] + r * math.sin(th) * math.sin(ph) * k)
    G = [[P(i, j) for j in range(m + 1)] for i in range(n)]
    for i in range(n):
        for j in range(m):
            q = [G[i][j], G[(i + 1) % n][j], G[(i + 1) % n][j + 1], G[i][j + 1]]
            out.append((q, col))
    return out

def hull(L, Wd, Hh, col, deck, y0=-0.6, bow=0.28, n=6):
    """A ship hull along x: pointed bow at +x, flat-ish stern, flat deck at height y0+Hh."""
    out = []
    xs = np.linspace(-L / 2, L / 2, n + 1)
    def half(x):
        k = (x + L / 2) / L
        if k > 1 - bow: return Wd / 2 * max(0.0, (1 - k) / bow) ** 0.7
        return Wd / 2 * (0.82 + 0.18 * min(1, k * 6))
    top, bot = y0 + Hh, y0
    for i in range(n):
        xa, xb = xs[i], xs[i + 1]; wa, wb = half(xa), half(xb)
        for s in (-1, 1):
            out.append(([(xa, top, s * wa), (xb, top, s * wb), (xb, bot, s * wb * 0.55), (xa, bot, s * wa * 0.55)], col))
        out.append(([(xa, bot, -wa * 0.55), (xb, bot, -wb * 0.55), (xb, bot, wb * 0.55), (xa, bot, wa * 0.55)], col))
        out.append(([(xa, top, -wa), (xb, top, -wb), (xb, top, wb), (xa, top, wa)], deck))
    w0 = half(xs[0])
    out.append(([(xs[0], top, -w0), (xs[0], top, w0), (xs[0], bot, w0 * 0.55), (xs[0], bot, -w0 * 0.55)], col))
    return out

def windows(face_x, y0, y1, z0, z1, rows, cols, col, side=-1, depth=0.02):
    """Little window quads on a wall facing -z (side=-1) or +z (side=+1) at x range..."""
    out = []
    for r in range(rows):
        for c in range(cols):
            a = z0 + (z1 - z0) * (c + 0.25) / cols; b = z0 + (z1 - z0) * (c + 0.75) / cols
            p = y0 + (y1 - y0) * (r + 0.3) / rows; q = y0 + (y1 - y0) * (r + 0.75) / rows
            out.append(([(a, p, face_x), (b, p, face_x), (b, q, face_x), (a, q, face_x)], col))
    return out

def _xform(faces, pos, yaw, scale, roll=0.0, pitch=0.0):
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cr, sr = math.cos(roll), math.sin(roll); cp, sp = math.cos(pitch), math.sin(pitch)
    out = []
    for pts, col in faces:
        q = []
        for x, y, z in pts:
            x, y, z = x * scale, y * scale, z * scale
            y, z = y * cr - z * sr, y * sr + z * cr          # roll around x (side to side)
            x, y = x * cp - y * sp, x * sp + y * cp          # pitch around z (bow up/down)
            q.append((pos[0] + x * cy + z * sy, pos[1] + y, pos[2] - x * sy + z * cy))
        out.append((q, col))
    return out

def model(name, opt, rng):
    """Faces in model space (y up, origin at the base/waterline centre, ship bows point +x)."""
    col = _hex(opt.get("color"), None)
    W_ = (245, 245, 240); RED = (190, 50, 45); BLK = (40, 40, 48); WOOD = (150, 98, 58); DW = (110, 70, 40)
    F = []
    if name in ("ship", "liner"):
        L = 12.0; F += hull(L, 2.2, 1.9, col or BLK, (200, 180, 150), y0=-0.9)
        F += cbox((-0.6, 1.0, 0), (8.2, 0.75, 1.7), W_) + cbox((-0.4, 1.75, 0), (6.8, 0.6, 1.5), W_) + cbox((1.6, 2.35, 0), (1.6, 0.5, 1.2), W_)
        nf = int(opt.get("funnels", 4))
        for i in range(nf):
            x = -3.0 + i * 1.7
            F += cyl((x, 2.3, 0), 0.38, 1.9, (230, 160, 60), n=10) + cyl((x, 3.85, 0), 0.4, 0.35, BLK, n=10)
        F += cyl((4.8, 1.0, 0), 0.06, 3.5, WOOD, n=5) + cyl((-5.0, 1.0, 0), 0.06, 3.2, WOOD, n=5)
        for k in range(14):
            x = -4.4 + k * 0.62
            for sg in (-1, 1): F.append(([(x, 0.55, sg * 1.09), (x + 0.22, 0.55, sg * 1.09), (x + 0.22, 0.75, sg * 1.09), (x, 0.75, sg * 1.09)], (250, 235, 170)))
            for sg in (-1, 1): F.append(([(x, 1.3, sg * 0.86), (x + 0.3, 1.3, sg * 0.86), (x + 0.3, 1.5, sg * 0.86), (x, 1.5, sg * 0.86)], (60, 70, 90)))
    elif name == "warship":
        L = 10.0; F += hull(L, 1.9, 1.5, col or (110, 118, 126), (130, 135, 140), y0=-0.7)
        F += cbox((-0.5, 0.8, 0), (4, 0.8, 1.2), (120, 126, 134)) + cbox((0, 1.6, 0), (1.4, 0.9, 0.9), (120, 126, 134))
        F += cyl((-1.5, 1.6, 0), 0.3, 1.2, (100, 104, 110)) + cyl((0.2, 2.5, 0), 0.05, 1.8, BLK, n=4)
        for x in (3.0, -3.3):
            F += cyl((x, 0.8, 0), 0.45, 0.4, (100, 106, 112)) + cyl((x + (0.4 if x > 0 else -0.4), 1.0, 0), 0.08, 1.4, BLK, n=6, axis="x")
    elif name == "tug":
        L = 5.0; F += hull(L, 1.8, 1.2, col or (200, 60, 45), (150, 110, 80), y0=-0.5, bow=0.35)
        F += cbox((-0.4, 0.7, 0), (2.2, 1.0, 1.3), W_) + cbox((0.0, 1.7, 0), (1.2, 0.6, 1.1), W_)
        F += cyl((-0.9, 1.7, 0), 0.25, 1.0, (230, 170, 40)) + cyl((-0.9, 2.7, 0), 0.27, 0.2, BLK)
    elif name in ("boat", "lifeboat", "raft"):
        if name == "raft":
            F += cbox((0, -0.05, 0), (2.2, 0.2, 1.6), col or (240, 200, 60))
        else:
            L = 3.0 if name == "lifeboat" else 3.6
            F += hull(L, 1.2, 0.6, col or ((235, 235, 230) if name == "lifeboat" else (60, 140, 200)), (150, 100, 60), y0=-0.25, bow=0.35)
            if name == "boat": F += cbox((-0.9, 0.35, 0), (0.4, 0.35, 0.6), BLK)
    elif name == "island":
        F += blob((0, -0.6, 0), 3.0, (232, 205, 150), n=10, m=4, seed=3, squash=0.35, jag=0.1)
        if opt.get("palm", True): F += model("palm", {}, rng)
    elif name == "iceberg":
        F += blob((0, -0.5, 0), 2.2, (235, 245, 252), n=7, m=4, seed=11, squash=1.0, jag=0.6)
    elif name in ("house", "home"):
        c = col or (240, 222, 190)
        F += cbox((0, 0, 0), (3.2, 2.2, 2.8), c)
        roof = (180, 70, 55); h0 = 2.2
        F += [([(-1.8, h0, -1.6), (1.8, h0, -1.6), (1.8, h0 + 1.3, 0), (-1.8, h0 + 1.3, 0)], roof),
              ([(-1.8, h0, 1.6), (1.8, h0, 1.6), (1.8, h0 + 1.3, 0), (-1.8, h0 + 1.3, 0)], roof),
              ([(-1.6, h0, -1.4), (-1.6, h0, 1.4), (-1.6, h0 + 1.15, 0)], c), ([(1.6, h0, -1.4), (1.6, h0, 1.4), (1.6, h0 + 1.15, 0)], c)]
        F += [([(-0.35, 0.0, -1.42), (0.35, 0.0, -1.42), (0.35, 1.4, -1.42), (-0.35, 1.4, -1.42)], (120, 70, 45))]
        for x in (-1.05, 1.05): F += [([(x - 0.35, 0.9, -1.42), (x + 0.35, 0.9, -1.42), (x + 0.35, 1.6, -1.42), (x - 0.35, 1.6, -1.42)], (150, 200, 235))]
        F += cbox((0.9, h0 + 0.5, 0.5), (0.4, 1.1, 0.4), (150, 80, 60))
    elif name == "building":
        h = float(opt.get("h", rng.uniform(5, 11))); w = float(opt.get("w", 3.2)); c = col or rng.choice([(200, 120, 90), (170, 160, 150), (120, 140, 170), (215, 190, 150), (150, 110, 140)])
        F += cbox((0, 0, 0), (w, h, w), c)
        win = (255, 225, 140) if opt.get("lit") else (120, 170, 210)
        rows = max(2, int(h / 1.1)); cols = max(2, int(w / 1.0))
        for r in range(rows):
            for k in range(cols):
                if opt.get("lit") and rng.random() < 0.35: continue
                a = -w / 2 + w * (k + 0.25) / cols; b = -w / 2 + w * (k + 0.7) / cols
                p = h * (r + 0.3) / rows; q = h * (r + 0.72) / rows
                F.append(([(a, p, -w / 2 - 0.01), (b, p, -w / 2 - 0.01), (b, q, -w / 2 - 0.01), (a, q, -w / 2 - 0.01)], win))
                F.append(([(-w / 2 - 0.01, p, a), (-w / 2 - 0.01, p, b), (-w / 2 - 0.01, q, b), (-w / 2 - 0.01, q, a)], win))
    elif name == "tower":   # a tall lattice tower (Eiffel-like)
        c = col or (120, 90, 70)
        for sx in (-1, 1):
            for sz in (-1, 1):
                F.append(([(sx * 2.6, 0, sz * 2.6), (sx * 2.0, 0, sz * 2.6), (sx * 0.35, 9.5, sz * 0.35), (sx * 0.45, 9.5, sz * 0.45)], c))
                F.append(([(sx * 2.6, 0, sz * 2.6), (sx * 2.6, 0, sz * 2.0), (sx * 0.35, 9.5, sz * 0.35), (sx * 0.45, 9.5, sz * 0.45)], c))
        F += cbox((0, 2.6, 0), (3.6, 0.35, 3.6), c) + cbox((0, 5.6, 0), (1.6, 0.3, 1.6), c)
        F += cone((0, 9.4, 0), 0.5, 4.5, c, n=4) + cyl((0, 13.6, 0), 0.04, 1.2, c, n=4)
    elif name in ("palace", "castle", "station"):
        c = col or ((235, 225, 205) if name != "castle" else (170, 165, 160))
        F += cbox((0, 0, 0), (7, 3, 3), c)
        if name == "castle":
            for x in (-3.5, 3.5): F += cyl((x, 0, -1.5), 0.8, 4.2, c) + cone((x, 4.2, -1.5), 0.95, 1.5, (180, 70, 60))
            for k in range(7): F += cbox((-3 + k, 3.0, -1.5), (0.5, 0.45, 0.2), c)
        elif name == "station":
            F = cbox((0, 0, 0), (9, 0.5, 3), (170, 160, 150)) + cbox((0, 3.0, 0), (9.6, 0.25, 3.6), (120, 70, 50))
            for x in (-4, -1.3, 1.3, 4): F += cyl((x, 0.5, 0.9), 0.12, 2.5, (90, 90, 100), n=6)
        else:
            F += cbox((0, 3, 0), (2.4, 1.6, 2.4), c) + cyl((0, 4.6, 0), 1.0, 0.8, c, r2=0.2) + cyl((0, 5.4, 0), 0.05, 1, BLK, n=4)
            for x in (-2.6, -1.3, 0, 1.3, 2.6): F += cyl((x, 0, -1.6), 0.15, 2.8, W_, n=6)
    elif name == "tank":
        F += cyl((0, 0, 0), float(opt.get("r", 2.2)), float(opt.get("h", 5.0)), col or (150, 140, 130), n=14) + cone((0, float(opt.get("h", 5.0)), 0), float(opt.get("r", 2.2)), 0.8, col or (150, 140, 130), n=14)
    elif name in ("plane", "smallplane"):
        big = name == "plane"; c = col or ((240, 240, 245) if big else (245, 245, 240))
        L = 7 if big else 4; r = 0.55 if big else 0.35
        F += cyl((-L / 2, 0, 0), r, L, c, n=8, axis="x", r2=r * 0.85) + cone((L / 2, 0, 0), r * 0.85, 0.9, c, n=8) if False else cyl((-L / 2, 0, 0), r, L, c, n=8, axis="x", r2=r * 0.85)
        F += cbox((0.2, -0.1, 0), (1.6 if big else 1.1, 0.12, L * 0.95 if big else L * 1.2), c)
        F += cbox((-L / 2 + 0.4, 0.2, 0), (0.7, 0.1, 2.2 if big else 1.4), c) + box((-L / 2 + 0.1, 0.2, -0.05), (0.8, 1.2 if big else 0.8, 0.1), (200, 60, 60) if big else (60, 110, 200))
        if not big: F += box((L / 2 - 0.05, -0.6, -0.05), (0.08, 1.2, 0.1), BLK)
    elif name == "rocket":
        c = col or (245, 245, 245)
        F += cyl((0, 0, 0), 0.6, 6, c, n=10) + cone((0, 6, 0), 0.6, 1.6, (200, 50, 45), n=10)
        for a in range(3): F += _xform(box((0.5, 0, -0.05), (0.7, 1.4, 0.1), (200, 50, 45)), (0, 0, 0), a * 120, 1)
    elif name == "lander":
        F += cbox((0, 0.6, 0), (1.6, 1.0, 1.6), (205, 170, 70)) + cbox((0, 1.6, 0), (1.3, 0.6, 1.3), (190, 190, 200))
        for sx in (-1, 1):
            for sz in (-1, 1): F += cyl((sx * 1.0, 0, sz * 1.0), 0.05, 0.9, (170, 170, 180), n=4)
    elif name == "train":
        c = col or (40, 90, 160)
        for k in range(int(opt.get("cars", 3))):
            x = -k * 3.4
            F += cbox((x, 0.4, 0), (3.1, 1.9, 1.5), c if k else (60, 60, 70))
            F += [([(x - 1.2 + j * 0.8, 1.3, -0.76), (x - 0.8 + j * 0.8, 1.3, -0.76), (x - 0.8 + j * 0.8, 1.9, -0.76), (x - 1.2 + j * 0.8, 1.9, -0.76)], (230, 230, 180)) for j in range(3)]
        F += cyl((0.9, 2.3, 0), 0.22, 0.8, BLK)
    elif name == "carriage":
        c = col or (120, 30, 40)
        F += cbox((0, 0.6, 0), (2.2, 1.5, 1.4), c) + cbox((0, 2.1, 0), (2.4, 0.12, 1.5), (60, 40, 30))
        F += [([(-0.5, 1.2, -0.71), (0.5, 1.2, -0.71), (0.5, 1.8, -0.71), (-0.5, 1.8, -0.71)], (230, 210, 150))]
        for x in (-0.8, 0.8):
            for z in (-0.75, 0.75): F += cyl((x, 0.55, z), 0.55, 0.12 * (1 if z > 0 else -1), (70, 45, 30), n=10, axis="z")
        F += cbox((1.9, 0.9, 0), (1.6, 0.08, 0.1), (90, 60, 40))
    elif name == "car":
        c = col or rng.choice([(200, 60, 60), (60, 120, 200), (240, 200, 60)])
        F += cbox((0, 0.3, 0), (3.4, 0.7, 1.6), c) + cbox((-0.2, 1.0, 0), (1.8, 0.6, 1.4), (180, 210, 235))
        for x in (-1.1, 1.1):
            for z in (-0.8, 0.8): F += cyl((x, 0.32, z), 0.32, 0.25 * (1 if z > 0 else -1), BLK, n=8, axis="z")
    elif name in ("tree", "pine", "palm"):
        if name == "pine": F += cyl((0, 0, 0), 0.15, 1.0, DW, n=6) + cone((0, 0.8, 0), 1.1, 2.4, col or (40, 110, 70), n=8) + cone((0, 2.1, 0), 0.8, 1.9, col or (50, 125, 80), n=8)
        elif name == "palm":
            F += cyl((0, 0, 0), 0.16, 3.4, (150, 110, 70), n=6, r2=0.11)
            for a in range(6):
                F += _xform([([(0, 3.4, -0.15), (0, 3.4, 0.15), (1.7, 2.7, 0.35), (2.0, 2.4, 0), (1.7, 2.7, -0.35)], (60, 150, 70))], (0, 0, 0), a * 60, 1)
        else: F += cyl((0, 0, 0), 0.2, 1.6, DW, n=6) + blob((0, 2.4, 0), 1.3, col or (70, 150, 70), n=8, m=5, seed=rng.randint(0, 99), jag=0.3)
    elif name == "rock": F += blob((0, 0.2, 0), 0.8, col or (130, 125, 120), n=7, m=4, seed=rng.randint(0, 99), squash=0.7, jag=0.5)
    elif name == "mountain": F += cone((0, 0, 0), 9, 8, col or (120, 130, 140), n=7) + cone((0, 5.4, 0), 2.6, 2.6, (240, 245, 250), n=7)
    elif name == "table": F += cbox((0, 0.75, 0), (2.0, 0.1, 1.1), col or WOOD) + sum([cbox((x, 0, z), (0.1, 0.75, 0.1), DW) for x in (-0.9, 0.9) for z in (-0.45, 0.45)], [])
    elif name == "desk": F += cbox((0, 0, 0), (2.2, 0.8, 1.0), col or WOOD) + cbox((0, 0.8, 0), (2.3, 0.08, 1.1), (190, 130, 80))
    elif name == "bed": F += cbox((0, 0, 0), (2.1, 0.5, 1.3), col or WOOD) + cbox((0, 0.5, 0), (2.0, 0.22, 1.2), (240, 240, 250)) + cbox((-0.8, 0.72, 0), (0.4, 0.14, 0.8), (255, 255, 255)) + cbox((-1.05, 0, 0), (0.1, 1.0, 1.3), DW)
    elif name == "chair": F += cbox((0, 0.45, 0), (0.55, 0.08, 0.55), col or WOOD) + cbox((-0.25, 0.45, 0), (0.06, 0.6, 0.55), col or WOOD) + sum([cbox((x, 0, z), (0.06, 0.45, 0.06), DW) for x in (-0.24, 0.24) for z in (-0.24, 0.24)], [])
    elif name == "bench": F += cbox((0, 0.45, 0), (2.0, 0.1, 0.5), col or WOOD) + cbox((0, 0, 0), (1.8, 0.45, 0.3), DW)
    elif name == "crate": F += cbox((0, 0, 0), (0.9, 0.9, 0.9), col or (196, 150, 90))
    elif name == "barrel": F += cyl((0, 0, 0), 0.4, 1.0, col or (150, 95, 55), n=10)
    elif name == "cannon": F += cbox((0, 0, 0), (1.0, 0.5, 0.8), WOOD) + cyl((-0.6, 0.65, 0), 0.2, 1.8, BLK, n=8, axis="x", r2=0.16)
    elif name == "statue": F += cbox((0, 0, 0), (1.4, 1.4, 1.4), col or (150, 150, 155))
    elif name == "fountain":
        st = col or (232, 226, 208)
        F += cyl((0, 0, 0), 1.5, 0.45, st, n=16) + cyl((0, 0.42, 0), 1.35, 0.05, (90, 170, 220), n=16)
        F += cyl((0, 0.45, 0), 0.25, 1.0, st, n=8) + cyl((0, 1.45, 0), 0.6, 0.12, st, n=12) + cyl((0, 1.56, 0), 0.5, 0.03, (120, 190, 235), n=12)
        F += cyl((0, 1.6, 0), 0.12, 0.6, st, n=6) + cone((0, 2.2, 0), 0.2, 0.35, (150, 205, 240), n=6)
    elif name == "pisa":
        wc = col or (236, 232, 218); sh = (200, 195, 180)
        for k in range(7):
            x = k * 0.09; y = k * 0.62
            F += cyl((x, y, 0), 0.62 if k else 0.68, 0.56, wc, n=12) + cyl((x, y + 0.56, 0), 0.66, 0.06, sh, n=12)
        F += cyl((0.65, 4.34, 0), 0.42, 0.5, wc, n=10) + cyl((0.65, 4.84, 0), 0.46, 0.06, sh, n=10)
    elif name == "column":
        F += cbox((0, 0, 0), (1.3, 0.5, 1.3), (190, 185, 175)) + cbox((0, 0.5, 0), (0.9, 0.5, 0.9), (205, 200, 190))
        F += cyl((0, 1.0, 0), 0.22, 3.2, (225, 220, 205), n=8) + cbox((0, 4.2, 0), (0.55, 0.2, 0.55), (205, 200, 190))
        F += cone((0, 4.4, 0), 0.16, 0.5, GOLD, n=6) + cbox((0, 4.75, 0), (0.7, 0.12, 0.08), GOLD)
    elif name == "moai":
        st = col or (125, 116, 104); dk = tuple(int(v * 0.72) for v in st)
        F += cbox((0, 0, 0), (0.9, 1.0, 0.6), st)
        F += cbox((0, 1.0, 0.02), (0.7, 1.25, 0.6), st)
        F += cbox((0, 1.85, -0.16), (0.74, 0.14, 0.34), dk)
        F += cbox((0, 1.3, -0.3), (0.16, 0.5, 0.18), dk)
        F += cbox((0, 1.05, -0.24), (0.38, 0.06, 0.14), dk)
        F += cbox((-0.4, 1.25, 0.02), (0.1, 0.55, 0.22), dk) + cbox((0.4, 1.25, 0.02), (0.1, 0.55, 0.22), dk)
        F += cbox((0, 2.25, 0.02), (0.72, 0.05, 0.6), dk)
    elif name == "bars":
        F += cbox((0, 0, 0), (4, 0.1, 0.15), (70, 70, 80)) + cbox((0, 2.6, 0), (4, 0.1, 0.15), (70, 70, 80))
        for k in range(11): F += cyl((-1.9 + k * 0.38, 0, 0), 0.04, 2.7, (70, 70, 80), n=5)
    elif name == "lamp": F += cyl((0, 0, 0), 0.07, 3.6, (50, 50, 60), n=5) + cbox((0, 3.6, 0), (0.35, 0.4, 0.35), (255, 230, 150))
    elif name == "sign": F += cyl((0, 0, 0), 0.06, 1.6, WOOD, n=5) + cbox((0, 1.4, 0), (1.4, 0.7, 0.08), col or (240, 220, 150))
    elif name == "wall": F += cbox((0, 0, 0), (float(opt.get("w", 6)), float(opt.get("h", 3)), 0.4), col or (180, 170, 160))
    elif name == "ring":
        F += torus((0, 0.4, 0), 0.32, 0.06, col or GOLD, n=18, m=5)
        F += cone((0, 0.76, 0), 0.13, 0.16, (190, 235, 255), n=6) + cone((0, 0.76, 0), 0.13, -0.1, (150, 210, 240), n=6)
    elif name == "flag":
        F += cyl((0, 0, 0), 0.025, 1.0, WHITE, n=5) + [([(0.02, 1.0, 0), (0.45, 0.88, 0), (0.02, 0.76, 0)], col or (220, 40, 40))]
    else:
        am = animal_model(name, opt)
        F += am if am is not None else obj_model(name, opt)
    return F

# ================================================================== small objects (3D props instead of emoji)
def sphere(c, r, col, n=10, m=6, squash=1.0):
    return blob(c, r, col, n=n, m=m, jag=0.0, squash=squash)

def torus(c, R, r, col, n=16, m=6, axis="z", a0=0.0, a1=2 * math.pi):
    """Ring of radius R (tube r); axis z = ring stands in the x-y plane, facing the camera."""
    def P(i, j):
        u = a0 + (a1 - a0) * i / n; v = 2 * math.pi * j / m
        x = (R + r * math.cos(v)) * math.cos(u); y = (R + r * math.cos(v)) * math.sin(u); z = r * math.sin(v)
        if axis == "y": x, y, z = x, z, y
        return (c[0] + x, c[1] + y, c[2] + z)
    return [([P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)], col) for i in range(n) for j in range(m)]

def _rotz(faces, ang, c=(0, 0, 0)):
    ca, sa = math.cos(ang), math.sin(ang); out = []
    for pts, col in faces:
        out.append(([(c[0] + (x - c[0]) * ca - (y - c[1]) * sa, c[1] + (x - c[0]) * sa + (y - c[1]) * ca, z) for x, y, z in pts], col))
    return out

def quad(x0, y0, x1, y1, z, col):   # flat rectangle facing the camera (-z)
    return [([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], col)]

def _disc(c, r, col, n=14, z=0.0):
    return [([(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n), c[2] + z) for i in range(n)], col)]

def _sheet(w, h, col, lines=(130, 130, 140), nl=6, y0=0.0):
    F = cbox((0, y0, 0), (w, h, 0.015), col)
    for k in range(nl):
        y = y0 + h * (0.8 - k * 0.6 / max(1, nl - 1)); ww = w * (0.7 if k % 3 == 2 else 0.8)
        F += quad(-ww / 2, y, ww / 2 - (0.1 * w if k == nl - 1 else 0), y + h * 0.035, -0.012, lines)
    return F

WOOD = (150, 98, 58); GOLD = (232, 180, 40); SILVER = (200, 205, 215); WHITE = (246, 246, 240); DARK = (45, 45, 55)

def obj_model(name, opt):
    """Small objects, about 1 unit tall, origin at the bottom centre, front facing -z (the camera)."""
    col = _hex(opt.get("color"), None); F = []
    if name in SCENT: return scent_model(name, opt, col)
    if name == "paper": F += _sheet(0.72, 0.95, col or WHITE)
    elif name == "note": F += _sheet(0.72, 0.95, col or (255, 240, 150)) + _rotz(cyl((0, 0.1, -0.05), 0.035, 0.75, (250, 200, 40), n=6), -0.6, (0, 0.1, 0)) + _rotz(cone((0, 0.1, -0.05), 0.035, -0.08, (230, 190, 150), n=6), -0.6, (0, 0.1, 0))
    elif name == "scroll":
        F += _sheet(0.7, 0.9, col or (236, 214, 165), (140, 110, 80), 5, 0.06)
        F += cyl((-0.42, 0.05, 0), 0.06, 0.84, (200, 170, 120), n=8, axis="x") + cyl((-0.42, 0.97, 0), 0.06, 0.84, (200, 170, 120), n=8, axis="x")
    elif name == "map":
        F += cbox((0, 0, 0), (1.0, 0.75, 0.015), col or (236, 220, 170))
        for x, y, w, h, c in ((-0.3, 0.2, 0.3, 0.3, (110, 170, 90)), (0.15, 0.35, 0.35, 0.25, (120, 175, 95)), (-0.05, 0.08, 0.2, 0.12, (150, 190, 110))):
            F += quad(x, y, x + w, y + h, -0.012, c)
        F += quad(0.25, 0.15, 0.3, 0.2, -0.014, (200, 50, 40))
    elif name == "ticket":
        c = col or (250, 150, 60)
        F += cbox((0, 0, 0), (1.0, 0.5, 0.015), c) + quad(0.22, 0.0, 0.24, 0.5, -0.012, (255, 255, 255))
        F += quad(-0.42, 0.18, 0.12, 0.32, -0.012, (255, 235, 200))
    elif name == "bill":
        F += cbox((0, 0, 0), (1.0, 0.48, 0.015), col or (120, 185, 120)) + _disc((0, 0.24, -0.012), 0.14, (190, 230, 180)) + quad(-0.46, 0.03, 0.46, 0.06, -0.012, (90, 150, 90))
    elif name == "frame":
        F += cbox((0, 0, 0), (1.0, 0.8, 0.07), col or GOLD) + quad(-0.4, 0.1, 0.4, 0.7, -0.04, (130, 190, 240)) + quad(-0.4, 0.1, 0.4, 0.32, -0.045, (90, 160, 80))
        F += _disc((0.2, 0.55, 0), 0.07, (255, 220, 80), z=-0.05)
    elif name == "disc":
        F += cyl((0, 0.5, -0.01), 0.5, 0.02, col or GOLD, n=20, axis="z") + _disc((0, 0.5, -0.02), 0.12, (120, 90, 30)) + _disc((0, 0.5, -0.025), 0.04, DARK)
        F += [(pts, (255, 230, 120)) for pts, _ in torus((0, 0.5, -0.022), 0.32, 0.01, GOLD, n=20, m=3)]
    elif name == "medal":
        F += cbox((-0.12, 0.55, 0), (0.12, 0.45, 0.02), (40, 80, 180)) + cbox((0.12, 0.55, 0), (0.12, 0.45, 0.02), (200, 40, 50))
        F += cyl((0, 0.32, -0.02), 0.3, 0.06, col or GOLD, n=14, axis="z") + _disc((0, 0.32, -0.03), 0.18, (255, 215, 90))
    elif name == "ball": F += sphere((0, 0.5, 0), 0.5, col or WHITE)
    elif name == "egg": F += sphere((0, 0.5, 0), 0.38, col or (245, 232, 205), squash=1.3)
    elif name == "tomato":
        F += sphere((0, 0.42, 0), 0.45, col or (220, 50, 40), squash=0.85)
        for k in range(5): F += _rotz(cbox((0, 0.78, 0), (0.06, 0.18, 0.06), (60, 150, 60)), (k - 2) * 0.45, (0, 0.78, 0))
    elif name == "potato": F += blob((0, 0.35, 0), 0.45, col or (190, 140, 80), squash=0.7, jag=0.25, seed=4)
    elif name == "carrot":
        F += cyl((0, 0.0, 0), 0.02, 0.75, col or (240, 130, 30), n=8, r2=0.16)
        for k in range(3): F += _rotz(cone((0, 0.75, 0), 0.05, 0.3, (70, 160, 60), n=5), (k - 1) * 0.35, (0, 0.75, 0))
    elif name == "banana":
        for k in range(6):
            a = -0.9 + k * 0.36; b = a + 0.36
            F += _rotz(cyl((0, 0, 0), 0.09, 0.2, col or (250, 215, 60), n=7, axis="x"), 0, (0, 0, 0)) if False else []
            p0 = (0.45 * math.sin(a), 0.45 - 0.45 * math.cos(a) + 0.1); p1 = (0.45 * math.sin(b), 0.45 - 0.45 * math.cos(b) + 0.1)
            F += cbox(((p0[0] + p1[0]) / 2, min(p0[1], p1[1]) - 0.04, 0), (abs(p1[0] - p0[0]) + 0.06, abs(p1[1] - p0[1]) + 0.12, 0.16), col or (250, 215, 60))
    elif name == "croissant":
        for k in range(5):
            a = math.pi * (0.15 + 0.7 * k / 4); F += sphere((0.4 * math.cos(a), 0.1 + 0.25 * math.sin(a), 0), 0.2 - 0.04 * abs(k - 2), col or (215, 150, 60), squash=0.8)
    elif name == "onigiri":
        V = [(-0.45, 0, 0), (0.45, 0, 0), (0, 0.8, 0)]
        F += [([(x, y, -0.15) for x, y, _ in V], WHITE), ([(x, y, 0.15) for x, y, _ in V], WHITE)]
        for i in range(3):
            a, b = V[i], V[(i + 1) % 3]; F.append(([(a[0], a[1], -0.15), (b[0], b[1], -0.15), (b[0], b[1], 0.15), (a[0], a[1], 0.15)], WHITE))
        F += quad(-0.18, 0.0, 0.18, 0.3, -0.16, (30, 45, 35))
    elif name == "cup":
        F += cyl((0, 0, 0), 0.5, 0.05, WHITE, n=14) + cyl((0, 0.05, 0), 0.26, 0.5, col or WHITE, n=12, r2=0.32)
        F += cyl((0, 0.5, 0), 0.3, 0.01, (110, 65, 35), n=12) + torus((0.36, 0.33, 0), 0.11, 0.035, col or WHITE, n=10, m=4)
    elif name == "milk": F += cyl((0, 0, 0), 0.25, 0.85, (215, 230, 245), n=12) + cyl((0, 0.01, 0), 0.23, 0.7, WHITE, n=12)
    elif name == "wine":
        F += cyl((0, 0, 0), 0.22, 0.03, (220, 235, 245), n=12) + cyl((0, 0.03, 0), 0.03, 0.45, (220, 235, 245), n=6)
        F += cyl((0, 0.48, 0), 0.1, 0.42, (220, 235, 245), n=12, r2=0.26) + cyl((0, 0.5, 0), 0.12, 0.2, col or (150, 30, 50), n=12, r2=0.2)
    elif name == "honey":
        F += cyl((0, 0, 0), 0.34, 0.7, col or (235, 160, 30), n=12) + cyl((0, 0.7, 0), 0.36, 0.14, (200, 60, 50), n=12) + cbox((0, 0.25, -0.33), (0.4, 0.25, 0.02), (250, 235, 190))
    elif name == "ice": F += cbox((0, 0, 0), (0.75, 0.75, 0.75), col or (190, 230, 250))
    elif name == "pill":
        F += cyl((-0.25, 0.25, 0), 0.22, 0.25, col or (220, 60, 60), n=10, axis="x", cap=False) + cyl((0, 0.25, 0), 0.22, 0.25, WHITE, n=10, axis="x", cap=False)
        F += sphere((-0.25, 0.25, 0), 0.22, col or (220, 60, 60), n=10, m=5) + sphere((0.25, 0.25, 0), 0.22, WHITE, n=10, m=5)
    elif name == "cake":
        F += cyl((0, 0, 0), 0.5, 0.35, col or (250, 190, 210), n=16) + cyl((0, 0.35, 0), 0.34, 0.3, WHITE, n=14) + cyl((0, 0.65, 0), 0.03, 0.22, (90, 160, 240), n=5)
        F += cone((0, 0.87, 0), 0.04, 0.1, (255, 200, 40), n=5)
        for k in range(8): F += sphere((0.5 * math.cos(k * 0.785), 0.36, 0.5 * math.sin(k * 0.785)), 0.06, (220, 40, 60), n=6, m=3)
    elif name == "fries":
        for k in range(7): F += _rotz(cbox((-0.24 + k * 0.08, 0.3, 0.02 * (k % 3)), (0.06, 0.6, 0.06), (250, 210, 70)), (k - 3) * 0.06, (0, 0.3, 0))
        F += cyl((0, 0, 0), 0.24, 0.55, col or (220, 40, 40), n=4, r2=0.34)
    elif name == "spoon":
        c = col or SILVER
        F += cbox((0, 0, 0), (0.09, 0.62, 0.035), c) + sphere((0, 0.78, 0), 0.2, c, n=10, m=5, squash=1.35)
        F += [([(x, y, -0.07) for x, y, _ in pts], tuple(int(v * 0.8) for v in c)) for pts, _ in _disc((0, 0.78, 0), 0.13, c, n=10)]
    elif name == "fork":
        c = col or SILVER; F += cbox((0, 0, 0), (0.09, 0.6, 0.035), c) + cbox((0, 0.6, 0), (0.3, 0.08, 0.035), c)
        for k in range(4): F += cbox((-0.12 + k * 0.08, 0.68, 0), (0.035, 0.3, 0.03), c)
    elif name == "scissors":
        c = col or (220, 50, 50); ang = 0.28 * float(opt.get("open", 1))
        for s in (-1, 1):
            blade = cbox((0, 0.5, 0.01 * s), (0.08, 0.55, 0.02), SILVER) + [(([(x, y, z) for x, y, z in pts]), SILVER) for pts, _ in cone((0, 1.05, 0.01 * s), 0.04, 0.0, SILVER, n=4)]
            ring = torus((0, 0.28, 0.01 * s), 0.13, 0.04, c, n=12, m=4)
            F += _rotz([(pts, cc) for pts, cc in blade] + [([(x + 0.0, y, z) for x, y, z in pts], cc) for pts, cc in ring], s * ang, (0, 0.5, 0))
        F += sphere((0, 0.5, -0.03), 0.04, DARK, n=6, m=3)
    elif name == "toilet":
        F += cyl((-0.4, 0.4, 0), 0.38, 0.8, col or WHITE, n=14, axis="x") + _disc((0, 0.4, 0), 0.14, (160, 130, 100))
        F += [([(y, x, z) for x, y, z in pts], cc) for pts, cc in []]
        F += cbox((0.0, 0.0, -0.38), (0.75, 0.4, 0.01), col or WHITE)
        F = [([(x, y, z - 0.0) for x, y, z in pts], cc) for pts, cc in F]
        F += [([(0.4 + 0.001, y, z) for _, y, z in pts], (160, 130, 100)) for pts, _ in _disc((0, 0.4, 0), 0.14, WHITE)] if False else []
    elif name == "soap":
        F += cbox((0, 0, 0), (0.75, 0.38, 0.45), col or (250, 170, 200))
        for k in range(3): F += sphere((-0.2 + k * 0.25, 0.5 + 0.1 * (k % 2), 0), 0.07 + 0.03 * k, (210, 235, 250), n=8, m=4)
    elif name == "books":
        for k, c in enumerate([(190, 60, 60), (60, 110, 180), (70, 150, 90)]):
            F += cbox((0.04 * (k % 2) - 0.02, k * 0.22, 0), (0.85 - k * 0.06, 0.2, 0.6), c) + cbox((0.04 * (k % 2) - 0.02 + 0.02, k * 0.22 + 0.02, 0), (0.85 - k * 0.06, 0.16, 0.56), (245, 240, 225))
    elif name == "clapper":
        F += cbox((0, 0, 0), (0.9, 0.55, 0.06), DARK) + _rotz(cbox((0, 0.58, 0), (0.92, 0.14, 0.06), DARK), 0.25, (-0.45, 0.58, 0))
        for k in range(4): F += _rotz(quad(-0.4 + k * 0.23, 0.6, -0.3 + k * 0.23, 0.7, -0.035, WHITE), 0.25, (-0.45, 0.58, 0))
    elif name == "clock":
        c = col or (220, 50, 50)
        F += cyl((0, 0.45, -0.12), 0.38, 0.24, c, n=16, axis="z") + _disc((0, 0.45, -0.13), 0.3, WHITE)
        F += quad(-0.015, 0.45, 0.015, 0.68, -0.135, DARK) + _rotz(quad(-0.015, 0.45, 0.015, 0.62, -0.136, DARK), -1.6, (0, 0.45, 0))
        F += sphere((-0.26, 0.86, 0), 0.12, SILVER, n=8, m=4) + sphere((0.26, 0.86, 0), 0.12, SILVER, n=8, m=4)
        F += cyl((-0.25, 0.0, 0), 0.04, 0.16, DARK, n=5) + cyl((0.25, 0.0, 0), 0.04, 0.16, DARK, n=5)
    elif name == "bulb":
        F += cyl((0, 0, 0), 0.15, 0.25, (150, 150, 160), n=10) + sphere((0, 0.58, 0), 0.35, col or (255, 235, 120), n=12, m=6)
    elif name == "trash":
        F += cyl((0, 0, 0), 0.3, 0.85, col or (150, 160, 170), n=12, r2=0.36) + cyl((0, 0.85, 0), 0.4, 0.06, (120, 130, 140), n=12) + cbox((0, 0.91, 0), (0.25, 0.06, 0.06), DARK)
    elif name == "drum":
        F += cyl((0, 0, 0), 0.45, 0.55, col or (200, 50, 50), n=16) + cyl((0, 0.55, 0), 0.46, 0.03, WHITE, n=16)
        F += _rotz(cyl((-0.1, 0.62, 0), 0.025, 0.5, WOOD, n=5, axis="x"), 0.4, (0, 0.62, 0)) + _rotz(cyl((-0.4, 0.62, 0.1), 0.025, 0.5, WOOD, n=5, axis="x"), -0.4, (0, 0.62, 0))
    elif name == "trumpet":
        F += cyl((-0.5, 0.4, 0), 0.04, 0.7, col or GOLD, n=8, axis="x") + cyl((0.2, 0.4, 0), 0.06, 0.35, col or GOLD, n=12, axis="x", r2=0.25)
        F += torus((-0.1, 0.4, 0), 0.13, 0.03, col or GOLD, n=10, m=4, a0=math.pi, a1=2 * math.pi)
        for k in range(3): F += cyl((-0.2 + k * 0.1, 0.44, 0), 0.025, 0.14, SILVER, n=5)
    elif name == "tv":
        F += cbox((0, 0.1, 0), (1.0, 0.7, 0.4), col or (90, 70, 60)) + quad(-0.4, 0.18, 0.25, 0.72, -0.205, (120, 200, 230))
        F += _disc((0.36, 0.6, 0), 0.05, (220, 200, 160), z=-0.21) + cbox((0, 0, 0), (0.6, 0.1, 0.3), DARK)
        F += _rotz(cyl((0, 0.8, 0), 0.015, 0.45, DARK, n=4), 0.5, (0, 0.8, 0)) + _rotz(cyl((0, 0.8, 0), 0.015, 0.45, DARK, n=4), -0.5, (0, 0.8, 0))
    elif name == "bike":
        c = col or (60, 140, 220)
        F += torus((-0.45, 0.35, 0), 0.32, 0.035, DARK, n=16, m=4) + torus((0.45, 0.35, 0), 0.32, 0.035, DARK, n=16, m=4)
        for (x0, y0, x1, y1) in ((-0.45, 0.35, 0.0, 0.35), (0.0, 0.35, 0.3, 0.75), (-0.2, 0.75, 0.3, 0.75), (-0.45, 0.35, -0.2, 0.75), (0.0, 0.35, -0.2, 0.75), (0.45, 0.35, 0.3, 0.75)):
            L = math.hypot(x1 - x0, y1 - y0); a = math.atan2(y1 - y0, x1 - x0)
            F += _rotz(cbox((x0 + L / 2, y0 - 0.025, 0), (L, 0.05, 0.05), c), a, (x0, y0, 0))
        F += cbox((-0.2, 0.78, 0), (0.25, 0.06, 0.12), DARK) + cbox((0.3, 0.88, 0), (0.06, 0.06, 0.4), DARK)
    elif name == "cart":
        c = col or SILVER
        F += cbox((0, 0.3, 0), (0.9, 0.5, 0.55), c) + cbox((0, 0.32, 0), (0.84, 0.46, 0.5), (90, 100, 110))
        F += cbox((-0.5, 0.75, 0), (0.05, 0.25, 0.5), (220, 50, 50))
        for x in (-0.35, 0.35):
            for z in (-0.2, 0.2): F += cyl((x, 0.0, z), 0.08, 0.06, DARK, n=8, axis="z") if False else sphere((x, 0.08, z), 0.08, DARK, n=6, m=3)
    elif name == "bolt":
        F += cyl((0, 0.7, 0), 0.25, 0.18, col or SILVER, n=6) + cyl((0, 0, 0), 0.11, 0.7, col or (170, 175, 185), n=8)
        for k in range(6): F += cyl((0, 0.05 + k * 0.11, 0), 0.125, 0.03, (150, 155, 165), n=8)
    elif name == "satellite":
        F += cbox((0, 0.3, 0), (0.4, 0.4, 0.4), col or GOLD) + cbox((-0.55, 0.45, 0), (0.6, 0.1, 0.35), (50, 80, 160)) + cbox((0.55, 0.45, 0), (0.6, 0.1, 0.35), (50, 80, 160))
        F += cone((0, 0.7, 0), 0.25, -0.15, WHITE, n=10) + cyl((0, 0.7, 0), 0.02, 0.2, SILVER, n=4)
    elif name == "moneybag":
        F += blob((0, 0.4, 0), 0.4, col or (205, 170, 110), squash=1.0, jag=0.1, seed=2) + cyl((0, 0.75, 0), 0.12, 0.1, (150, 110, 60), n=8) + cone((0, 0.85, 0), 0.18, 0.15, (205, 170, 110), n=8)
        F += _disc((0, 0.4, -0.42), 0.14, (60, 150, 70))
    elif name == "abacus":
        F += cbox((0, 0, 0), (1.0, 0.08, 0.15), WOOD) + cbox((0, 0.72, 0), (1.0, 0.08, 0.15), WOOD) + cbox((-0.46, 0, 0), (0.08, 0.8, 0.15), WOOD) + cbox((0.46, 0, 0), (0.08, 0.8, 0.15), WOOD)
        for r in range(4):
            y = 0.17 + r * 0.16; F += cyl((-0.42, y, 0), 0.01, 0.84, DARK, n=4, axis="x")
            for b in range(5): F += sphere((-0.3 + b * 0.09 + (0.2 if b > 2 else 0) * (r % 2), y, 0), 0.045, [(220, 60, 60), (60, 130, 220), (240, 200, 40), (70, 170, 90)][r], n=6, m=3)
    elif name == "printer":
        F += cbox((0, 0, 0), (0.9, 0.4, 0.6), col or (220, 222, 228)) + cbox((0, 0.4, 0.1), (0.6, 0.25, 0.04), WHITE) + cbox((0, 0.15, -0.35), (0.6, 0.03, 0.15), WHITE) + quad(0.25, 0.28, 0.4, 0.34, -0.305, (80, 200, 120))
    elif name == "flower":
        F += [([(-0.015, 0, 0), (0.015, 0, 0), (0.015, 0.5, 0), (-0.015, 0.5, 0)], (60, 140, 50))]
        F += cone((0, 0.45, 0), 0.14, 0.12, col or (240, 80, 120), n=5) + sphere((0, 0.56, 0), 0.05, (255, 220, 60), n=5, m=3)
    elif name == "bush": F += blob((0, 0.35, 0), 0.6, col or (60, 135, 60), n=7, m=4, squash=0.75, jag=0.35, seed=int(opt.get("seed", 3)))
    elif name == "fence":
        for k in range(5): F += cbox((-1.6 + k * 0.8, 0, 0), (0.1, 0.8, 0.1), col or (235, 230, 220))
        F += cbox((0, 0.5, 0), (3.4, 0.08, 0.05), col or (235, 230, 220)) + cbox((0, 0.25, 0), (3.4, 0.08, 0.05), col or (235, 230, 220))
    elif name == "cactus":
        c = col or (70, 150, 80); F += cyl((0, 0, 0), 0.2, 1.8, c, n=7) + cyl((0.2, 0.7, 0), 0.12, 0.35, c, n=6, axis="x") + cyl((0.5, 0.7, 0), 0.12, 0.6, c, n=6)
        F += cyl((-0.55, 1.0, 0), 0.11, 0.35, c, n=6, axis="x") + cyl((-0.5, 1.0, 0), 0.11, 0.5, c, n=6)
    elif name == "umbrella":
        F += cyl((0, 0, 0), 0.04, 2.0, WHITE, n=5)
        for k in range(8):
            a0, a1 = k * math.pi / 4, (k + 1) * math.pi / 4
            F.append(([(0, 2.3, 0), (1.2 * math.cos(a0), 1.8, 1.2 * math.sin(a0)), (1.2 * math.cos(a1), 1.8, 1.2 * math.sin(a1))], (230, 60, 60) if k % 2 else WHITE))
    elif name == "pot":
        F += cyl((0, 0, 0), 0.22, 0.4, col or (190, 100, 60), n=8, r2=0.3) + blob((0, 0.75, 0), 0.38, (60, 140, 60), n=7, m=4, squash=1.2, jag=0.3, seed=5)
    elif name == "shelf":
        F += cbox((0, 0, 0), (2.0, 2.2, 0.4), col or (130, 85, 50))
        for r in range(3):
            y = 0.25 + r * 0.7
            for k in range(9):
                F += cbox((-0.85 + k * 0.2, y, -0.12), (0.15, 0.45 + 0.1 * ((k * 7 + r) % 3), 0.25), [(190, 60, 60), (60, 110, 180), (70, 150, 90), (230, 190, 60), (140, 90, 160)][(k + r) % 5])
    elif name == "rug": F += [([(-1.4, 0.01, -0.9), (1.4, 0.01, -0.9), (1.4, 0.01, 0.9), (-1.4, 0.01, 0.9)], col or (170, 60, 60)), ([(-1.1, 0.015, -0.6), (1.1, 0.015, -0.6), (1.1, 0.015, 0.6), (-1.1, 0.015, 0.6)], (220, 180, 90))]
    elif name == "wallframe": F += [(pts, cc) for pts, cc in obj_model("frame", opt)]
    elif name == "hydrant": F += cyl((0, 0, 0), 0.15, 0.6, (210, 50, 40), n=8) + sphere((0, 0.6, 0), 0.15, (210, 50, 40), n=8, m=3) + cyl((-0.25, 0.4, 0), 0.06, 0.5, (210, 50, 40), n=6, axis="x")
    elif name == "flask": F += cyl((0, 0, 0), 0.25, 0.3, (190, 225, 240), n=8, r2=0.08) + cyl((0, 0.3, 0), 0.07, 0.25, (190, 225, 240), n=6) + cyl((0, 0.01, 0), 0.2, 0.15, col or (90, 220, 120), n=8, r2=0.14)
    elif name in ("apple", "greenapple", "peach", "orange", "lemon", "pear", "onion", "coconut", "kiwi"):
        C = {"apple": (215, 40, 45), "greenapple": (140, 200, 70), "peach": (250, 170, 120), "orange": (250, 150, 30), "lemon": (250, 225, 60),
             "pear": (190, 210, 80), "onion": (200, 140, 90), "coconut": (120, 80, 50), "kiwi": (140, 105, 60)}[name]
        sq = {"lemon": 0.8, "pear": 1.25, "onion": 0.95}.get(name, 0.92)
        F += sphere((0, 0.45, 0), 0.45, col or C, n=12, m=7, squash=sq)
        if name == "pear": F += sphere((0, 0.85, 0), 0.26, col or C, n=10, m=5)
        if name in ("apple", "greenapple", "pear", "peach"):
            F += cyl((0, 0.8 + (0.25 if name == "pear" else 0), 0), 0.03, 0.18, (100, 70, 40), n=5)
            F += _rotz(blob((0.12, 0.95 + (0.25 if name == "pear" else 0), 0), 0.12, (70, 160, 60), n=6, m=3, squash=0.4, jag=0.0), 0.4, (0, 0.95, 0))
        if name == "onion": F += cone((0, 0.82, 0), 0.08, 0.25, (170, 120, 70), n=5)
        if name == "orange": F += sphere((0, 0.88, 0), 0.05, (80, 140, 50), n=5, m=3)
    elif name == "strawberry":
        F += cyl((0, 0.0, 0), 0.03, 0.7, col or (225, 40, 55), n=10, r2=0.36)
        F += sphere((0, 0.68, 0), 0.36, col or (225, 40, 55), n=10, m=5, squash=0.5)
        for k in range(10): F += sphere((0.3 * math.cos(k * 0.63), 0.3 + 0.25 * (k % 3) / 2, -0.25 + 0.0 * k), 0.025, (250, 230, 120), n=4, m=2)
        for k in range(5): F += _rotz(cone((0, 0.82, 0), 0.06, 0.22, (60, 150, 60), n=4), (k - 2) * 0.5, (0, 0.82, 0))
    elif name == "cherry":
        for x in (-0.2, 0.2):
            F += sphere((x, 0.22, 0), 0.22, col or (190, 20, 40), n=10, m=5)
            F += _rotz(cyl((x, 0.4, 0), 0.02, 0.55, (90, 120, 40), n=4), -x * 1.5, (x, 0.4, 0))
    elif name == "grapes":
        for r, row in enumerate([4, 3, 3, 2, 1]):
            for k in range(row): F += sphere((-0.12 * (row - 1) + 0.24 * k, 0.9 - r * 0.18, (k % 2) * 0.08), 0.13, col or (130, 60, 160), n=7, m=4)
        F += cyl((0, 0.95, 0), 0.025, 0.15, (100, 70, 40), n=4)
    elif name == "watermelon":
        F += sphere((0, 0.45, 0), 0.5, col or (60, 150, 60), n=12, m=7, squash=0.85)
        for k in range(5): F += _rotz(cbox((0, 0.02, -0.0), (0.04, 0.86, 0.9), (40, 110, 40)), (k - 2) * 0.35, (0, 0.45, 0)) if False else []
    elif name == "pineapple":
        F += blob((0, 0.42, 0), 0.32, col or (220, 170, 50), n=10, m=6, squash=1.3, jag=0.08, seed=3)
        for k in range(7): F += _rotz(cone((0, 0.8, 0.03 * (k % 2)), 0.07, 0.45, (60, 150, 60), n=4), (k - 3) * 0.3, (0, 0.8, 0))
    elif name == "avocado":
        F += sphere((0, 0.45, 0), 0.38, col or (70, 110, 40), n=10, m=6, squash=1.3)
        F += [([(x, y, -0.33) for x, y, _ in pts], (200, 220, 120)) for pts, _ in _disc((0, 0.42, 0), 0.26, (0, 0, 0), n=12)]
        F += [([(x, y, -0.36) for x, y, _ in pts], (140, 90, 50)) for pts, _ in _disc((0, 0.38, 0), 0.12, (0, 0, 0), n=10)]
    elif name == "broccoli":
        F += cyl((0, 0, 0), 0.12, 0.5, (150, 200, 100), n=7, r2=0.18)
        for k in range(6): F += sphere((0.22 * math.cos(k * 1.05), 0.65 + 0.06 * (k % 2), 0.22 * math.sin(k * 1.05)), 0.2, col or (50, 130, 50), n=7, m=4)
        F += sphere((0, 0.78, 0), 0.22, col or (60, 140, 55), n=7, m=4)
    elif name == "corn":
        F += cyl((0, 0.0, 0), 0.14, 0.9, col or (250, 210, 60), n=8, r2=0.1) + cone((0, 0.9, 0), 0.1, 0.1, (250, 210, 60), n=8)
        for s_ in (-1, 1): F += _rotz(cbox((s_ * 0.12, 0.0, 0), (0.12, 0.75, 0.2), (110, 170, 70)), s_ * 0.25, (s_ * 0.12, 0, 0))
    elif name == "pepper":
        F += _rotz(cyl((0, 0.15, 0), 0.02, 0.75, col or (220, 30, 30), n=8, r2=0.13), -0.3, (0, 0.15, 0)) + _rotz(cyl((0, 0.9, 0), 0.03, 0.15, (70, 140, 50), n=5), -0.3, (0, 0.15, 0))
    elif name == "eggplant":
        F += _rotz(blob((0, 0.45, 0), 0.3, col or (100, 50, 130), n=10, m=6, squash=1.6, jag=0.0), -0.25, (0, 0.45, 0))
        F += _rotz(cone((0, 0.88, 0), 0.14, 0.15, (70, 140, 50), n=5), -0.25, (0, 0.45, 0))
    elif name == "cucumber":
        F += _rotz(blob((0, 0.45, 0), 0.16, col or (60, 140, 60), n=8, m=5, squash=2.8, jag=0.0), -0.5, (0, 0.45, 0))
    elif name == "garlic":
        F += blob((0, 0.32, 0), 0.32, col or (245, 240, 225), n=10, m=6, squash=0.9, jag=0.15, seed=2) + cone((0, 0.6, 0), 0.08, 0.25, (240, 235, 220), n=5)
    elif name == "mushroom":
        F += cyl((0, 0, 0), 0.12, 0.5, (245, 240, 225), n=8) + blob((0, 0.55, 0), 0.4, col or (220, 50, 40), n=10, m=5, squash=0.55, jag=0.0)
        for k in range(5): F += sphere((0.25 * math.cos(k * 1.3), 0.68, 0.25 * math.sin(k * 1.3) - 0.05), 0.05, (255, 255, 255), n=5, m=3)
    elif name == "lettuce":
        for k in range(7): F += blob((0.15 * math.cos(k * 0.9), 0.35, 0.15 * math.sin(k * 0.9)), 0.32, col or (110, 190, 80), n=7, m=4, squash=0.9, jag=0.35, seed=k)
    elif name == "goo":   # a flood / wave of thick liquid: slab with a lumpy crest
        w, h, d = float(opt.get("w", 10)), float(opt.get("h", 1.0)), float(opt.get("d", 3)); c = col or (90, 50, 20)
        F += cbox((0, 0, 0), (w, h, d), c)
        for k in range(int(w / 1.2) + 1): F += blob((-w / 2 + k * 1.2, h, -d / 2 + 0.3), 0.7, tuple(min(255, int(v * 1.15)) for v in c), n=6, m=4, squash=0.6, jag=0.3, seed=k)
    elif name == "wheat":
        for k in range(5):
            x = -0.2 + k * 0.1; F += _rotz(cyl((x, 0, 0), 0.015, 0.7, (200, 170, 80), n=4), (k - 2) * 0.12, (x, 0, 0))
            F += _rotz(blob((x, 0.85, 0), 0.08, (225, 185, 80), squash=2.2, jag=0.1, seed=k), (k - 2) * 0.12, (x, 0, 0))
    return F

# ================================================================== fragrance props
# A colour with a 4th value is a decal: no ink outline, drawn that much nearer than its real depth.
def _wrap(x0, y0, x1, y1, r, col, bias=0.06):
    """Rectangle wrapped on a vertical cylinder; x is arc length from the front (-z)."""
    n = max(1, int(abs(x1 - x0) / 0.09)); out = []
    P = lambda x, y: (r * math.sin(x / r), y, -r * math.cos(x / r))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        out.append(([P(a, y0), P(b, y0), P(b, y1), P(a, y1)], tuple(col[:3]) + (bias,)))
    return out

def _text_quads(txt, h, col, put, px=22, font=None):
    """Text as run-length quads; put(x0, y0, x1, y1, col) places one (x centred on 0, y up from 0)."""
    import studio
    path = next((p for p in studio.BLACK_FONT + ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if os.path.exists(p)), None)
    f = ImageFont.truetype(font or path, px, layout_engine=ImageFont.Layout.BASIC) if font else ImageFont.truetype(path, px); box = f.getbbox(txt); w, hh = box[2] - box[0], box[3] - box[1]
    im = Image.new("L", (w, hh), 0); ImageDraw.Draw(im).text((-box[0], -box[1]), txt, font=f, fill=255)
    A = np.asarray(im) > 110; s = h / hh; out = []
    for j in range(hh):
        i = 0
        while i < w:
            if A[j, i]:
                k = i
                while k < w and A[j, k]: k += 1
                out += put((i - w / 2) * s, (hh - j - 1.15) * s, (k - w / 2) * s, (hh - j) * s, col); i = k
            i += 1
    return out

def _mix(a, b, k): return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
def _mango_col(k):   # k: 0 bottom .. 1 top
    return _mix((240, 95, 45), (250, 185, 50), k / 0.5) if k < 0.5 else _mix((250, 185, 50), (150, 195, 45), (k - 0.5) / 0.5)

def _leaf(x, y, L, ang, line, put_line):
    """Leaf outline + midrib made of thin segments."""
    ca, sa = math.cos(ang), math.sin(ang); R = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    up = [R(L * k / 6, 0.17 * L * math.sin(math.pi * k / 6)) for k in range(7)]
    dn = [R(L * k / 6, -0.17 * L * math.sin(math.pi * k / 6)) for k in range(7)]
    out = []
    for path in (up, dn, [R(0, 0), R(L, 0)]):
        for a, b in zip(path, path[1:]): out += put_line(a, b, line)
    return out

def _part(faces, k):
    """Smooth part: no ink between its faces, one ink contour around it (parts are told apart by k)."""
    return [(pts, tuple(c[:3]) + (0.0, k)) for pts, c in faces]

_LIGHT = np.array([-0.5, 0.55, -0.67])
def _lit(c, pts, out, gloss=0.5, power=14, amb=0.55):
    """Colour c with light baked in (key light up-left in front of the object, plus a glossy highlight)."""
    n = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0])); L = np.linalg.norm(n)
    if L < 1e-12: return tuple(int(v) for v in c)
    n = n / L
    if np.dot(n, out) < 0: n = -n
    h = _LIGHT + np.array([0, 0, -1.0]); h /= np.linalg.norm(h)
    k = amb + (1 - amb) * 1.25 * max(0.0, float(n @ _LIGHT)); sp = gloss * max(0.0, float(n @ h)) ** power
    return tuple(int(min(255, v * k + 255 * sp)) for v in c)

VINE = [(0, .035), (.022, .062), (.05, .085), (.082, .088), (.078, .05), (.105, .045), (.135, .018), (.108, -.012), (.112, -.045), (.118, -.085), (.078, -.078), (.055, -.085), (.045, -.125), (.022, -.15), (0, -.18)]
def _vine_leaf(place, k, bias, scale=1.0, tilt=0.0, relief=0.04):
    """Raised metal vine leaf hanging from its stem; place(x, y, out) puts a point on the carrier surface."""
    E = VINE + [(-x, y) for x, y in VINE[-2:0:-1]]; ce = (0.0, -0.02); ct, st = math.cos(tilt), math.sin(tilt); out = []
    tips = {3, 6, 9, 14, 19, 22, 25}; GO = (226, 180, 88)
    def pt(i, rho):
        x, y = E[i % len(E)]; x = ce[0] + (x - ce[0]) * rho; y = ce[1] + (y - ce[1]) * rho
        h = relief * (0.3 + 0.7 * math.sqrt(max(0.0, 1 - rho ** 2.4))) + (relief * 0.42 * math.sin(math.pi * min(1, rho * 0.95)) if (i % len(E)) in tips else 0)
        x, y = x * scale, y * scale
        return place(x * ct - y * st, x * st + y * ct, h)
    R_ = (1.0, 0.8, 0.58, 0.36, 0.16, 0.0)
    for i in range(len(E)):
        x0, x1 = E[i], E[(i + 1) % len(E)]
        def base(q): x, y = q[0] * scale, q[1] * scale; return place(x * ct - y * st, x * st + y * ct, 0.0)
        out.append(([base(x0), base(x1), pt(i + 1, 1.0), pt(i, 1.0)], (128, 88, 30, bias, k)))      # thickness of the edge
        for r0, r1 in zip(R_, R_[1:]):
            q = [pt(i, r0), pt(i + 1, r0), pt(i + 1, r1)] + ([pt(i, r1)] if r1 > 0 else [])
            out.append((q, _lit(GO, q, (0, 0, -1), 0.75, 10, 0.42) + (bias + 0.01, k)))
    stem = [(0.0, 0.03, .03, .013), (-.006, .07, .036, .011), (-.002, .11, .036, .009), (.018, .145, .03, .008), (.034, .152, .026, .007)]
    for (x0, y0, h0, w0), (x1, y1, h1, w1) in zip(stem, stem[1:]):
        f = lambda x, y, h: place((x * ct - y * st) * scale, (x * st + y * ct) * scale, h)
        out.append(([f(x0 - w0, y0, h0), f(x0, y0, h0 + .01), f(x1, y1, h1 + .01), f(x1 - w1, y1, h1)], (255, 226, 150, bias + 0.03, k + 1)))
        out.append(([f(x0, y0, h0 + .01), f(x0 + w0, y0, h0), f(x1 + w1, y1, h1), f(x1, y1, h1 + .01)], (170, 122, 48, bias + 0.03, k + 1)))
    return out

def _metal(c, r, h, k, col=(222, 188, 112), n=20):
    """Polished metal cylinder: bright and dark vertical bands."""
    out = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; am = (a0 + a1) / 2; x = math.cos(am)
        g = 0.62 + 0.5 * math.exp(-((x + 0.45) / 0.16) ** 2) + 0.3 * math.exp(-((x - 0.55) / 0.12) ** 2) - 0.22 * math.exp(-((x - 0.05) / 0.2) ** 2)
        q = [(c[0] + r * math.cos(a0), c[1], c[2] + r * math.sin(a0)), (c[0] + r * math.cos(a1), c[1], c[2] + r * math.sin(a1)), (c[0] + r * math.cos(a1), c[1] + h, c[2] + r * math.sin(a1)), (c[0] + r * math.cos(a0), c[1] + h, c[2] + r * math.sin(a0))]
        out.append((q, tuple(int(min(255, v * g * 1.15)) for v in col) + (0.0, k)))
    out.append(([(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + h, c[2] + r * math.sin(2 * math.pi * i / n)) for i in range(n)], (250, 226, 160, 0.0, k)))
    return out

_torso_cache = []
def _torso_bottle():
    if _torso_cache: return list(_torso_cache)
    prof = [(0, .25, .165), (.06, .25, .17), (.13, .252, .182), (.2, .246, .178), (.28, .226, .16), (.36, .212, .148), (.44, .216, .15), (.52, .24, .158), (.6, .274, .168), (.68, .31, .172), (.745, .335, .165), (.79, .325, .15), (.825, .27, .13), (.855, .17, .112), (.88, .108, .1), (.9, .1, .095)]
    PY, PA, PB = (np.array(v) for v in zip(*prof))
    def ab(y): return float(np.interp(y, PY, PA)), float(np.interp(y, PY, PB))
    G = lambda v, s_: math.exp(-(v / s_) ** 2)
    sg = lambda v, w: 1 / (1 + math.exp(-max(-40, min(40, v / w))))
    def bump(x, y):          # relief of the muscles, outwards
        X = abs(x); h = 0.0
        edge = 0.628 + 1.5 * (X - 0.12) ** 2                                   # lower edge of the pectorals
        h += 0.05 * sg(y - edge, 0.007) * (1 - sg(y - 0.775, 0.022)) * (1 - 0.75 * G(X, 0.022)) * (1 - sg(X - 0.262, 0.016))
        for cy, w in ((0.572, 0.062), (0.492, 0.058), (0.415, 0.054)):         # six-pack
            h += 0.024 * math.exp(-abs((X - 0.057) / 0.043) ** 3.2) * math.exp(-abs((y - cy) / 0.034) ** 3.2)
        for cy in (0.585, 0.525, 0.465): h += 0.015 * math.exp(-(((X - 0.165) + (y - cy) * 0.5) / 0.03) ** 2 - ((y - cy) / 0.022) ** 2)   # ribs
        h += 0.02 * math.exp(-((X - 0.14) / 0.05) ** 2 - ((y - 0.37) / 0.05) ** 2)                                                      # obliques
        v = y - (0.19 + 0.95 * (X - 0.06)); h -= 0.02 * G(v, 0.022) * sg(X - 0.06, 0.012) * (1 - sg(X - 0.2, 0.012))                     # V line
        h += 0.028 * math.exp(-((X - 0.3) / 0.045) ** 2 - ((y - 0.735) / 0.05) ** 2)                                                    # shoulders
        h -= 0.012 * G(x, 0.013) * sg(y - 0.3, 0.02) * (1 - sg(y - 0.8, 0.02)) + 0.014 * math.exp(-(x / 0.014) ** 2 - ((y - 0.355) / 0.014) ** 2)
        h += 0.012 * math.exp(-((X - 0.075 - (0.835 - y) * 0.9) / 0.05) ** 2 - ((y - 0.815) / 0.012) ** 2)                               # collar bones
        return h
    def P(u, y, extra=0.0):   # u: angle, 0 = front (-z), positive to the right
        a, b = ab(y); sq = 0.55 + 0.45 * min(1, y / 0.12)                       # squarer foot
        f = lambda v: math.copysign(abs(v) ** sq, v); x, z = a * f(math.sin(u)), -b * f(math.cos(u))
        h = (bump(x, y) * max(0.0, math.cos(u)) ** 0.35 if math.cos(u) > 0 else 0) + extra; L = math.hypot(x / a ** 2, z / b ** 2) or 1
        return (x + x / a ** 2 / L * h, y, z + z / b ** 2 / L * h)
    def tone(y, x, a):
        c = _mix((58, 152, 156), (18, 86, 98), (y - .1) / .2) if y < .3 else _mix((18, 86, 98), (13, 56, 66), (y - .3) / .16) if y < .46 else _mix((13, 56, 66), (24, 25, 30), min(1, (y - .46) / .17))
        clear = max(min(1, max(0, (0.125 - y) / 0.03)), min(1, max(0, (abs(x) / a - 0.84) / 0.1)) * min(1, max(0, (0.3 - y) / 0.08)))
        return _mix(c, (206, 230, 232), clear)
    F = []
    us = list(np.linspace(-math.pi / 2, math.pi / 2, 67)) + list(np.linspace(math.pi / 2, 3 * math.pi / 2, 11))[1:]
    ys = np.concatenate([np.linspace(0, 0.3, 24), np.linspace(0.3, 0.8, 66)[1:], np.linspace(0.8, 0.9, 8)[1:]])
    V = [[P(u, float(y)) for u in us] for y in ys]
    for j in range(len(ys) - 1):
        ym = float(ys[j] + ys[j + 1]) / 2; a, _ = ab(ym)
        for i in range(len(us) - 1):
            q = [V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]]; um = (us[i] + us[i + 1]) / 2
            c = _lit(tone(ym, q[0][0], a), q, (math.sin(um), 0, -math.cos(um)), 0.55 if ym > 0.105 else 0.3, 16, 0.6)
            if ym < 0.1 and abs(um) < 1.6 and int((um + 1.6) * 7) % 5 == 0: c = _mix(c, (120, 160, 166), 0.45)      # refractions in the foot
            F.append((q, c + (0.0, 1)))
    F.append(([V[-1][i] for i in range(len(us) - 1)], (30, 30, 34, 0.0, 1)))
    def onbody(x, y, h):
        y += 0.225; a, _ = ab(y); u = math.asin(max(-1, min(1, (x + 0.03) / a))); return P(u, y, h + 0.012 - bump(x + 0.03, y) * 0.6)
    F += _vine_leaf(onbody, 40, 0.22, 1.0, 0.16, 0.055)
    for q in range(3): F += _metal((0, 0.9 + 0.026 * q, 0), 0.104 - 0.004 * q, 0.02, 60 + q)
    F += _metal((0, 0.978, 0), 0.085, 0.045, 64) + _metal((0, 1.023, 0), 0.072, 0.09, 65)
    for q, _ in torus((0.052, 0.945, -0.125), 0.056, 0.0095, GOLD, n=20, m=6): F.append((q, _lit((222, 184, 104), q, np.mean(q, 0) - np.array([0.052, 0.945, -0.125]), 0.6, 8, 0.5) + (0.12, 70)))
    _torso_cache[:] = F
    return list(F)

_ARABIC = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_KHAMRAH = "\ufe93\ufeae\ufee4\ufea7"      # the Arabic word in presentation forms, already in visual order
def _clip(poly, a, b, c):
    """Part of a 2D polygon where a*x + b*y >= c."""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        u, v = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if u >= 0: out.append(p)
        if (u >= 0) != (v >= 0): t = u / (u - v); out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out

def _cut(rect, ang, step, tone, place, k, phase=0.0):
    """Cut-crystal flutes over a rectangle (x0, y0, x1, y1): every flute is a dark edge, body, light side and a white glint."""
    x0, y0, x1, y1 = rect; R0 = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; a, b = -math.sin(ang), math.cos(ang); out = []
    d = [a * x + b * y for x, y in R0]; i = math.floor(min(d) / step - 1)
    while i * step < max(d):
        for f0, f1, g, wh in ((0, .16, .62, 0), (.16, .52, .92, 0), (.52, .78, 1.12, .1), (.78, .9, 1.15, .62), (.9, 1, .8, 0)):
            q = _clip(_clip(R0, a, b, (i + f0 + phase) * step), -a, -b, -(i + f1 + phase) * step)
            if len(q) > 2:
                c = tone(sum(x for x, _ in q) / len(q), sum(y for _, y in q) / len(q))
                out.append(([place(x, y) for x, y in q], tuple(int(min(255, v * g + (255 - min(255, v * g)) * wh)) for v in c) + (0.0, k)))
        i += 1
    return out

_khamrah_cache = []
def _khamrah():
    """Lattafa Khamrah: square cut-crystal decanter with amber juice, clear cut cap and a gold plate."""
    if _khamrah_cache: return list(_khamrah_cache)
    F = []; CL = (214, 210, 208)
    G = lambda v, w: math.exp(-(v / w) ** 2)
    def side(rot, w, ch, y0, y1, k, body, main):
        cr, sr = math.cos(rot), math.sin(rot)
        place = lambda x, y, z=0.0: (x * cr + (w + z) * sr, y, x * sr - (w + z) * cr)
        W = w - ch; out = []; sh = 1.0 if main else 0.86
        def amber(x, y):
            c = _mix((214, 124, 34), (150, 74, 18), min(1, abs(x + 0.05) / 0.3)); c = _mix(c, (240, 168, 62), 0.55 * G(y - 0.5, 0.09)); return tuple(v * sh for v in c)
        def clear(x, y): return tuple(v * sh for v in _mix(CL, (184, 140, 92), 0.25 if body else 0.0))
        def cap(x, y):      # the gold sprayer glows through the middle of the cap
            return tuple(v * sh for v in _mix((222, 220, 220), (232, 196, 96), 0.85 * G(x, 0.075) * (1 if y < y1 - 0.09 else 0.15)))
        e = 0.035
        if body:
            n = 4
            for a in range(n):
                xa, xb = -W + e + (2 * W - 2 * e) * a / n, -W + e + (2 * W - 2 * e) * (a + 1) / n
                for ya, yb in ((y0 + 0.11, y0 + 0.3), (y0 + 0.3, y1 - 0.14), (y1 - 0.14, y1 - 0.03)):
                    out += _cut((xa, ya, xb, yb), 0.85 if main else -0.95, 0.062, amber, place, k)
                out += _cut((xa, y0 + 0.02, xb, y0 + 0.11), (-0.85 if a < n / 2 else 0.85), 0.05, clear, place, k)
            out += _cut((-W, y0, W, y0 + 0.02), 0, 0.03, clear, place, k) + _cut((-W, y1 - 0.03, W, y1), 0, 0.03, clear, place, k)
        else:
            for a in range(6):
                xa, xb = -W + e + (2 * W - 2 * e) * a / 6, -W + e + (2 * W - 2 * e) * (a + 1) / 6
                for ya, yb in ((y0 + 0.03, y1 - 0.09), (y1 - 0.09, y1 - 0.025)): out += _cut((xa, ya, xb, yb), -0.95 if main else 0.85, 0.07, cap, place, k)
            out += _cut((-W, y0, W, y0 + 0.03), 0, 0.03, clear, place, k) + _cut((-W, y1 - 0.025, W, y1), 0, 0.025, clear, place, k)
        for xa, xb in ((-W, -W + e), (W - e, W)): out += _cut((xa, y0 + 0.02, xb, y1 - 0.025), math.pi / 2, 0.0175, (lambda x, y: _mix(clear(x, y), (190, 112, 40), 0.35)) if body else clear, place, k)
        r2 = rot + math.pi / 4; c2, s2 = math.cos(r2), math.sin(r2); D = (w + W) / math.sqrt(2); h = ch / math.sqrt(2)      # chamfered corner
        out += _cut((-h, y0, h, y1), math.pi / 2, h * 0.7, lambda x, y: _mix((236, 234, 232), (206, 140, 66), 0.4 if body and y > y0 + 0.1 else 0), lambda x, y: (x * c2 + D * s2, y, x * s2 - D * c2), k)
        return out
    for q in range(4):
        rot = q * math.pi / 2; F += side(rot, 0.31, 0.04, 0, 0.63, 1, True, q % 2 == 0) + side(rot, 0.302, 0.04, 0.642, 1.06, 2, False, q % 2 == 0)
    def lid(w, ch, y, c, k): W = w - ch; F.append(([(-W, y, -w), (W, y, -w), (w, y, -W), (w, y, W), (W, y, w), (-W, y, w), (-w, y, W), (-w, y, -W)], c + (0.0, k)))
    lid(0.31, 0.04, 0.63, (206, 178, 142), 1); lid(0.302, 0.04, 1.06, (240, 238, 238), 2); lid(0.2, 0.03, 1.061, (222, 218, 214), 2)
    fl = lambda a, b, c, d, q, z=-0.322, bias=0.42: [([(a, b, z), (c, b, z), (c, d, z), (a, d, z)], tuple(q[:3]) + (bias,))]
    px0, px1, py0, py1 = -0.05, 0.19, 0.13, 0.4                                   # gold plate, lower right
    for a in range(9): F.append(([(px0 + (px1 - px0) * (a + da) / 9, yy, -0.32) for da, yy in ((0, py0), (1, py0), (1, py1), (0, py1))], _mix((255, 226, 134), (222, 160, 48), abs(a - 3) / 6) + (0.3, 3)))
    cx = (px0 + px1) / 2; put = lambda dy: (lambda a, b, c, d, q: fl(a + cx, b + dy, c + cx, d + dy, q))
    WH = (255, 253, 240)
    F += _text_quads(_KHAMRAH, 0.078, WH, put(0.285), 26, _ARABIC) + _text_quads("KHAMRAH", 0.03, WH, put(0.23), 18) + _text_quads("Lattafa", 0.026, WH, put(0.168), 18)
    _khamrah_cache[:] = _xform([([(x * 1.2, y, z * 1.2) for x, y, z in q], c) for q, c in F], (0, 0, 0), -15, 1)
    return list(_khamrah_cache)

def scent_model(name, opt, col):
    F = []
    if name == "khamrah": return _khamrah()
    if name == "khamrahbox":        # black carton with gold frame on a pale wood base
        w, d = 0.37, 0.33; GD = (240, 200, 104)
        F += _part(cbox((0, 0, 0), (2 * w, 0.24, 2 * d), (222, 198, 164)), 1) + _part(cbox((0, 0.24, 0), (2 * w, 1.06, 2 * d), (38, 36, 38)), 2)
        z = -d - 0.004; fl = lambda a, b, c, d_, q: [([(a, b, z), (c, b, z), (c, d_, z), (a, d_, z)], tuple(q[:3]) + (0.3,))]
        for k in range(9): F += fl(-w + 0.03 * (k % 3), 0.02 + 0.024 * k, w - 0.05 * (k % 2), 0.027 + 0.024 * k, (196, 164, 124))
        for a, b, c, e in ((-w + .035, .28, w - .035, .3), (-w + .035, 1.24, w - .035, 1.26), (-w + .035, .28, -w + .055, 1.26), (w - .055, .28, w - .035, 1.26)): F += fl(a, b, c, e, GD)
        for ang in (0.0, 0.17):     # two crossed squares
            P = [(0.185 * x * math.cos(ang) - 0.185 * y * math.sin(ang), 0.8 + 0.185 * x * math.sin(ang) + 0.185 * y * math.cos(ang)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
                L = math.hypot(x1 - x0, y1 - y0); nx, ny = -(y1 - y0) / L * 0.004, (x1 - x0) / L * 0.004
                F.append(([(x0 + nx, y0 + ny, z), (x1 + nx, y1 + ny, z), (x1 - nx, y1 - ny, z), (x0 - nx, y0 - ny, z)], GD + (0.3,)))
        put = lambda dy: (lambda a, b, c, e, q: fl(a, b + dy, c, e + dy, q))
        F += _text_quads(_KHAMRAH, 0.115, GD, put(0.79), 26, _ARABIC) + _text_quads("KHAMRAH", 0.042, GD, put(0.71), 18) + _text_quads("Lattafa", 0.04, GD, put(0.42), 18)
        return _xform(F, (0, 0, 0), 14, 1)
    if name in ("datepalm", "dates"):
        def date(x, y, z, r, tilt, k, c=(136, 66, 30)):
            q = []
            for pts, _ in _rotz(sphere((x, y, z), r, c, n=14, m=10, squash=1.75), tilt, (x, y, z)):
                m_ = np.mean(pts, 0) - np.array([x, y, z]); a = math.atan2(m_[2], m_[0]); w = 0.88 + 0.16 * math.cos(a * 7 + m_[1] / r * 1.5)
                q.append((pts, _lit(tuple(v * w for v in c), pts, m_, 0.6, 12, 0.6) + (0.0, k)))
            return q
        if name == "dates":
            for k, (x, y, z, t) in enumerate(((-0.42, 0.24, 0.05, 1.15), (0.42, 0.24, 0.08, -1.2), (0.0, 0.22, -0.18, 1.45), (-0.2, 0.52, 0.02, 0.75), (0.24, 0.52, 0.0, -0.7), (0.02, 0.82, 0.04, 0.12))):
                F += date(x, y, z, 0.185, t, k + 1, ((136, 66, 30), (158, 82, 34), (120, 54, 26))[k % 3])
            return F + _rotz(cyl((0.02, 1.12, 0.04), 0.07, 0.05, (214, 176, 98), n=8), 0.0)
        F += [(q, c) for q, c in scent_model("mangopalm", opt, None) if len(c) == 3]
        for j in range(6): F += _wrap(-0.2, 0.35 + 0.42 * j, 0.2, 0.39 + 0.42 * j, 0.165 - 0.008 * j, (122, 84, 50), 0.05)
        k = 1
        for bx, bz in ((-0.42, -0.25), (0.42, -0.25), (0.0, -0.45)):
            F += cbox((bx * 0.9, 2.55, bz * 0.8), (0.05, 0.5, 0.05), (232, 180, 70))
            for a, b, c in ((-.14, 2.5, 0), (.14, 2.5, 0), (0, 2.42, -.12), (-.1, 2.24, -.04), (.1, 2.24, -.04), (0, 2.04, 0)):
                F += _part(sphere((bx + a, b, bz + c), 0.105, (170, 86, 34) if k % 2 else (204, 116, 44), n=8, m=5, squash=1.35), k); k += 1
        return F
    if name == "cinnamon":          # rolled quills tied together
        for k, (x, y, z, L) in enumerate(((-0.24, 0.2, 0.05, 1.5), (0.24, 0.2, 0.05, 1.42), (0.0, 0.2, -0.14, 1.56), (-0.18, 0.51, 0.02, 1.46), (0.18, 0.51, 0.0, 1.5))):
            c = ((172, 96, 48), (186, 108, 56), (158, 84, 42))[k % 3]
            for pts, _ in cyl((x, y, -L / 2 + z), 0.17, L, c, n=16, axis="z", cap=False): F.append((pts, _lit(c, pts, np.mean(pts, 0) - np.array([x, y, np.mean(pts, 0)[2]]), 0.25, 10, 0.6) + (0.0, k + 1)))
            zf = -L / 2 + z
            F += [(q, cc + (0.02,)) for q, cc in _disc((x, y, 0), 0.165, (214, 146, 88), z=zf - 0.004)]
            for t in range(26):     # spiral of the roll
                a0, a1 = t * 0.5, (t + 1) * 0.5; r0, r1 = 0.15 - 0.0052 * t, 0.15 - 0.0052 * (t + 1); w = 0.011
                P = lambda a, r: (x + r * math.cos(a), y + r * math.sin(a), zf - 0.01)
                F.append(([P(a0, r0), P(a1, r1), P(a1, max(0, r1 - w)), P(a0, max(0, r0 - w))], (104, 52, 26, 0.05)))
        return _xform(F, (0, 0, 0), 52, 1)
    if name == "nutmeg":            # a whole nut and a cut half with its veins
        for pts, c in sphere((0.33, 0.34, 0.12), 0.3, (150, 104, 66), n=16, m=10, squash=1.12):
            m_ = np.mean(pts, 0) - np.array([0.33, 0.34, 0.12]); F.append((pts, _lit(tuple(v * (0.94 + 0.1 * math.sin(m_[0] * 60 + m_[1] * 25)) for v in c), pts, m_, 0.25, 10, 0.6) + (0.0, 1)))
        F += _part(sphere((-0.28, 0.34, 0.0), 0.31, (128, 84, 52), n=16, m=9), 2)
        for k, (r, c) in enumerate(((0.3, (110, 70, 44)), (0.27, (226, 190, 146)))): F += [(q, cc + (0.3 + 0.04 * k,)) for q, cc in _disc((-0.28, 0.34, 0), r, c, z=-0.2)]
        for k in range(11):
            a = k * 2 * math.pi / 11; pts = [(-0.28 + r * math.cos(a + 0.5 * math.sin(r * 26 + k)), 0.34 + r * math.sin(a + 0.5 * math.sin(r * 26 + k))) for r in (0.25, 0.2, 0.15, 0.1, 0.05)]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                L = math.hypot(x1 - x0, y1 - y0) or 1; nx, ny = -(y1 - y0) / L * 0.011, (x1 - x0) / L * 0.011
                F.append(([(x0 + nx, y0 + ny, -0.21), (x1 + nx, y1 + ny, -0.21), (x1 - nx, y1 - ny, -0.21), (x0 - nx, y0 - ny, -0.21)], (124, 70, 42, 0.42)))
        return F
    if name == "bergamot":          # green-yellow citrus with a cut half
        def skin(x, y, z, r, k):
            return [(pts, _lit(_mix((150, 184, 48), (214, 208, 70), (np.mean(pts, 0)[1] - y) / r * 0.5 + 0.5), pts, np.mean(pts, 0) - np.array([x, y, z]), 0.35, 12, 0.62) + (0.0, k)) for pts, _ in sphere((x, y, z), r, (170, 196, 60), n=18, m=12, squash=1.06)]
        F += skin(0.33, 0.42, 0.2, 0.4, 1) + cyl((0.33, 0.83, 0.2), 0.03, 0.08, (110, 90, 50), n=6) + _rotz(blob((0.46, 0.87, 0.18), 0.17, (74, 158, 66), n=8, m=3, squash=0.25, jag=0.0), 0.3, (0.33, 0.9, 0.2)) + skin(-0.3, 0.38, -0.02, 0.38, 2)
        for k, (r, c) in enumerate(((0.37, (176, 192, 60)), (0.34, (250, 248, 214)))): F += [(q, cc + (0.35 + 0.04 * k,)) for q, cc in _disc((-0.3, 0.38, 0), r, c, z=-0.25)]
        for k in range(9):
            a0, a1 = 2 * math.pi * (k + 0.07) / 9, 2 * math.pi * (k + 0.93) / 9; P = lambda a, r: (-0.3 + r * math.cos(a), 0.38 + r * math.sin(a), -0.27)
            F.append(([P((a0 + a1) / 2, 0.04), P(a0, 0.28), P((a0 * 2 + a1) / 3, 0.305), P((a0 + a1 * 2) / 3, 0.305), P(a1, 0.28)], ((226, 224, 104) if k % 2 else (214, 216, 86)) + (0.47,)))
        return F
    if name == "praline":           # caramel squares full of nuts
        for k, (x, y, z, yaw) in enumerate(((-0.36, 0, 0.1, 12), (0.38, 0, 0.1, -14), (0.0, 0.31, 0.0, 6))):
            B = [(q, _lit((206, 122, 44) if k < 2 else (220, 136, 52), q, np.mean(q, 0) - np.array([0, 0.15, 0]), 0.3, 10, 0.68) + (0.0, 10 * k + 1)) for q, _ in cbox((0, 0, 0), (0.66, 0.3, 0.56), (206, 122, 44))]
            for i, (a, b, c) in enumerate(((-.2, .3, -.14), (.05, .31, -.18), (.22, .3, -.02), (-.08, .31, .06), (.14, .3, .17), (-.24, .3, .16), (-.18, .13, -.28), (.1, .17, -.28), (.25, .1, -.28))):
                B += [(q, _lit((238, 200, 142), q, np.mean(q, 0) - np.array([a, b, c]), 0.4, 10, 0.65) + (0.0, 10 * k + 2)) for q, _ in sphere((a, b, c), 0.085, WHITE, n=10, m=7)]
            F += _xform(B, (x, y, z), yaw, 1)
        return F
    if name == "tuberose":          # nardo: a spike of white star flowers with pink buds on top
        F += cyl((0, 0, 0), 0.028, 1.25, (104, 158, 84), n=6)
        for s_ in (-1, 1): F.append(([(0.02 * s_, 0.02, 0), (0.3 * s_, 0.6, 0.04), (0.1 * s_, 0.02, 0.03)], (92, 158, 82)))
        k = 1
        for x, y, r, z in ((-0.17, 0.62, 0.2, -0.05), (0.18, 0.7, 0.2, -0.05), (-0.13, 0.9, 0.185, -0.09), (0.14, 1.0, 0.17, -0.09), (0.0, 0.76, 0.2, -0.16), (-0.05, 1.12, 0.14, -0.12)):
            for ring in (0, 1):
                for i in range(6 if not ring else 5):
                    a = 2 * math.pi * i / (6 if not ring else 5) + 0.3 * ring + x * 3; L = r * (1 - 0.35 * ring); w = L * 0.3; zz = z - 0.025 * ring
                    P = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a), zz - 0.02 * u / L)
                    F += _part([([P(0, 0), P(L * .35, w), P(L * .75, w * .85), P(L, 0), P(L * .75, -w * .85), P(L * .35, -w)], (255, 253, 246) if ring else (244, 236, 226))], k); k += 1
            F += _part(sphere((x, y, z - 0.05), r * 0.16, (250, 222, 130), n=8, m=5), k); k += 1
        for x, y, t in ((0.09, 1.22, -0.5), (-0.07, 1.3, 0.4), (0.03, 1.38, -0.1)): F += _part(_rotz(sphere((x, y, -0.02), 0.05, (244, 190, 196), n=8, m=6, squash=2.0), t, (x, y, 0)), k); k += 1
        return F
    if name == "resin":             # tears of myrrh and benzoin
        for k, (x, y, z, r, c) in enumerate(((-0.34, 0.26, 0.05, 0.27, (172, 78, 34)), (0.32, 0.28, 0.08, 0.29, (226, 160, 74)), (0.0, 0.2, -0.24, 0.2, (240, 190, 110)), (-0.02, 0.6, 0.05, 0.25, (196, 100, 40)))):
            F += [(q, _lit(c, q, np.mean(q, 0) - np.array([x, y, z]), 0.7, 9, 0.62) + (0.0, k + 1)) for q, _ in blob((x, y, z), r, c, n=9, m=6, jag=0.22, seed=k + 5)]
        return F
    if name == "pond":              # oasis water
        for k, (r, c) in enumerate(((1.0, (150, 196, 120)), (0.93, (60, 160, 190)), (0.7, (92, 190, 210)))):
            F.append(([(r * 1.7 * math.cos(a) * (1 + 0.06 * math.sin(3 * a)), 0.012 + 0.01 * k, r * math.sin(a) * (1 + 0.08 * math.cos(2 * a))) for a in np.linspace(0, 2 * math.pi, 29)[:-1]], c + (0.02 * k,)))
        return F
    if name == "pedestal":
        c = col or (250, 243, 232); return _part(cyl((0, 0, 0), 0.62, 0.8, c, n=32, cap=False), 1) + _part([([(0.62 * math.cos(a), 0.8, 0.62 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 33)[:-1]], (255, 253, 248))], 2)
    if name == "torsobottle":       # Le Beau Le Parfum: sculpted torso flacon, black fading to teal and clear glass
        return _torso_bottle()
    elif name == "greentin":        # its can
        G_ = col or (112, 156, 132); GL = (222, 190, 112); r = 0.29
        F += _part(cyl((0, 0, 0), r, 1.1, G_, n=30), 1) + _part(cyl((0, 1.1, 0), r + 0.008, 0.02, GL, n=30), 2) + _part(cyl((0, 0, 0), r + 0.008, 0.02, GL, n=30, cap=False), 3)
        for y in (0.08, 0.115, 0.15, 0.185, 0.89, 0.925, 0.96, 0.995): F += _wrap(-0.45, y, 0.45, y + 0.009, r + 0.002, (84, 124, 102), 0.25) + _wrap(-0.45, y + 0.009, 0.45, y + 0.016, r + 0.002, (144, 186, 162), 0.25)
        put = lambda y: (lambda a, b, c, d, q: _wrap(a, b + y, c, d + y, r + 0.004, q, 0.14))
        F += _text_quads("Jean Paul", 0.062, (240, 214, 140), put(0.735)) + _text_quads("GAULTIER", 0.058, (240, 214, 140), put(0.66)) + _text_quads("LE BEAU", 0.032, (240, 214, 140), put(0.59), 18)
        W_ = lambda x, y, h: ((r + .004 + h) * math.sin(x / r), y + 0.43, -(r + .004 + h) * math.cos(x / r))
        F += _vine_leaf(W_, 40, 0.14, 0.95, 0.0, 0.02)
        F += _wrap(-0.13, 0.385, 0.13, 0.44, r + 0.028, (158, 28, 44), 0.24) + _text_quads("LE PARFUM", 0.026, (250, 232, 180), lambda a, b, c, d, q: _wrap(a, b + 0.4, c, d + 0.4, r + 0.03, q, 0.3), 18)
    elif name in ("cocopalm", "coconuts"):
        def nut(x, y, z, r, k): return _part(sphere((x, y, z), r, (128, 82, 50), n=12, m=8), k) + [(q, c + (0.1,)) for q, c in sum((_disc((x + a * r, y + b * r, z), r * 0.12, (60, 36, 24), z=z - r * 0.93) for a, b in ((-.18, .2), (.18, .2), (0, -.08))), [])]
        if name == "cocopalm":
            F += [(q, c) for q, c in scent_model("mangopalm", opt, None) if len(c) == 3]
            for k, (x, y, z) in enumerate(((-0.2, 2.72, -0.2), (0.2, 2.7, -0.2), (0, 2.5, -0.26), (-0.36, 2.85, 0.0), (0.36, 2.85, 0.0))): F += nut(x, y, z, 0.2, k + 1)
        else:                       # a whole coconut and an open half
            F += nut(0.36, 0.42, 0.25, 0.42, 1); c0 = (-0.25, 0.4, -0.1); r = 0.42
            F += _part(sphere(c0, r, (128, 82, 50), n=14, m=8), 2)
            for k, (rr, c) in enumerate(((0.42, (104, 64, 40)), (0.37, (255, 252, 244)), (0.24, (226, 236, 232)))):
                F.append(([(c0[0] + rr * math.cos(a), c0[1] + rr * math.sin(a), c0[2] - 0.3 - 0.02 * k) for a in np.linspace(0, 2 * math.pi, 25)[:-1]], c + (0.35 + 0.05 * k,)))
    elif name == "pina":
        n, m = 11, 8; rad = lambda j: 0.33 * math.sin(math.pi * (0.13 + 0.76 * j / m)) ** 0.6; yy = lambda j: 0.04 + 0.78 * j / m
        for j in range(m):
            for i in range(n):
                q = lambda ii, jj: (rad(jj) * math.cos(2 * math.pi * (ii + 0.5 * jj) / n), yy(jj), rad(jj) * math.sin(2 * math.pi * (ii + 0.5 * jj) / n))
                F.append(([q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)], (246, 184, 52) if (i + j) % 2 else (232, 152, 38)))
        for ring, (cnt, L, tilt) in enumerate(((8, 0.42, 0.95), (7, 0.52, 0.55), (5, 0.6, 0.2))):
            for k in range(cnt):
                a = 2 * math.pi * (k + 0.5 * ring) / cnt; ca, sa = math.cos(a), math.sin(a); r0 = 0.1; w = 0.065
                tip = (ca * (r0 + L * math.sin(tilt)), 0.8 + L * math.cos(tilt), sa * (r0 + L * math.sin(tilt)))
                F.append(([(ca * r0 - sa * w, 0.8, sa * r0 + ca * w), (ca * r0 + sa * w, 0.8, sa * r0 - ca * w), tip], (74 + 16 * ring, 160 + 14 * ring, 76)))
    elif name == "pinaplant":
        for k in range(9):
            a = 2 * math.pi * k / 9; ca, sa = math.cos(a), math.sin(a)
            F.append(([(ca * 0.1 - sa * 0.1, 0, sa * 0.1 + ca * 0.1), (ca * 0.1 + sa * 0.1, 0, sa * 0.1 - ca * 0.1), (ca * 0.85, 0.55 + 0.1 * (k % 2), sa * 0.85)], (84, 162, 82)))
        F += [([(a * 0.62, b * 0.62 + 0.3, c * 0.62) for a, b, c in q], cc) for q, cc in scent_model("pina", {}, None)]
    elif name == "irisflower":
        V_, L_ = (112, 78, 200), (164, 132, 232)
        F += cyl((0, 0, 0), 0.025, 0.72, (86, 150, 74), n=6) + [([(0.03, 0.05, 0), (0.2, 0.62, 0.02), (0.1, 0.05, 0.03)], (96, 164, 82)), ([(-0.03, 0.05, 0), (-0.22, 0.5, 0.02), (-0.1, 0.05, 0.03)], (80, 146, 72))]
        def petal(a, L, w, c, z, k):
            R_ = lambda u, v: (u * math.cos(a) - v * math.sin(a), 0.76 + u * math.sin(a) + v * math.cos(a), z)
            return _part([([R_(0, 0)] + [R_(L * q, w * math.sin(math.pi * q ** 1.3)) for q in (.2, .4, .6, .8, .92)] + [R_(L, 0)] + [R_(L * q, -w * math.sin(math.pi * q ** 1.3)) for q in (.92, .8, .6, .4, .2)], c)], k)
        for k, a in enumerate((1.05, 1.57, 2.09)): F += petal(a, 0.38, 0.13, L_, -0.03 - 0.02 * (k == 1), k + 1)
        for k, a in enumerate((-0.25, 3.39, -1.57)): F += petal(a, 0.36, 0.15, V_, -0.09 - 0.03 * (k == 2), k + 5) + petal(a, 0.17, 0.035, (255, 206, 70), -0.14, k + 9)
    elif name == "cypress":
        F += cyl((0, 0, 0), 0.12, 0.5, (118, 82, 54), n=6)
        prof = ((0.3, .12), (0.7, .5), (1.4, .58), (2.4, .46), (3.3, .26), (4.0, .02)); n = 9
        for q, ((y0, r0), (y1, r1)) in enumerate(zip(prof, prof[1:])):
            for i in range(n):
                a0, a1 = 2 * math.pi * (i + q / 2) / n, 2 * math.pi * (i + 1 + q / 2) / n
                F.append(([(r0 * math.cos(a0), y0, r0 * math.sin(a0)), (r0 * math.cos(a1), y0, r0 * math.sin(a1)), (r1 * math.cos(a1), y1, r1 * math.sin(a1)), (r1 * math.cos(a0), y1, r1 * math.sin(a0))], (58, 128 + 7 * (i % 3), 82)))
    elif name == "mangopalm":         # a palm loaded with mangoes
        F += cyl((0, 0, 0), 0.17, 3.0, (166, 120, 76), n=8, r2=0.11)
        for k in range(8):
            leaf = [([(0, 3.0, -0.12), (0, 3.0, 0.12), (0.9, 3.3, 0.34), (0.9, 3.3, -0.34)], (92, 190, 82)), ([(0.9, 3.3, -0.34), (0.9, 3.3, 0.34), (1.9, 2.55, 0.0)], (72, 168, 74))]
            F += _xform(leaf, (0, 0, 0), k * 45 + 12, 1)
        fruit = scent_model("mango", {}, None)
        for k, (x, y, z) in enumerate(((-0.32, 2.3, -0.25), (0.3, 2.25, -0.28), (0.0, 2.05, -0.36), (-0.55, 2.55, -0.1), (0.55, 2.55, -0.1))):
            F += _part([([(a * 0.42 + x, b * 0.42 + y, c * 0.42 + z) for a, b, c in pts], q) for pts, q in fruit], k + 1)
        return F
    if name in ("lemonfruit", "lemontree"):
        def lemon(x, y, z, sc, k):
            L = sphere((0, 0, 0), 0.4, (255, 226, 55), n=14, m=9, squash=0.86) + _rotz(cone((0, 0.33, 0), 0.13, 0.16, (250, 214, 45), n=8), -1.57)
            L += _rotz(cone((0, 0.33, 0), 0.11, 0.12, (240, 210, 50), n=8), 1.57)
            return _part([([(a * sc + x, b * sc + y, c * sc + z) for a, b, c in pts], q) for pts, q in _rotz(L, 0.35)], k)
        if name == "lemonfruit":
            return lemon(0, 0.42, 0, 1.0, 1) + _rotz(blob((-0.32, 0.86, -0.05), 0.2, (90, 175, 70), n=8, m=3, squash=0.25, jag=0.0), -0.35, (-0.32, 0.86, 0))
        F += cyl((0, 0, 0), 0.17, 1.5, (130, 92, 60), n=8, r2=0.12)
        for k, (x, y, z, rr) in enumerate(((0, 2.2, 0, 0.8), (-0.6, 1.9, 0.1, 0.55), (0.6, 1.95, 0, 0.58), (0.05, 2.7, 0.1, 0.55))): F += blob((x, y, z), rr, (92, 178 + 6 * k, 78), n=9, m=6, squash=0.85, jag=0.15, seed=k + 3)
        for k, (x, y, z) in enumerate(((-0.6, 1.6, -0.6), (0.0, 1.75, -0.85), (0.6, 1.65, -0.6), (-0.3, 2.3, -0.8), (0.4, 2.45, -0.75), (0.0, 2.95, -0.55))): F += lemon(x, y, z, 0.42, k + 1)
        return F
    if name == "mangoperfume":      # Armaf Odyssey Go Mango: mug-shaped bottle in a mango-leaf sleeve
        CAP, SHO, ORG, LIME, CREAM, GOLDT = (250, 208, 70), (240, 192, 62), (240, 150, 25), (176, 204, 40), (255, 224, 170), (255, 236, 170)
        r = 0.295
        F += cyl((0, 0, 0), r, 0.69, ORG, n=18) + cyl((0, 0.69, 0), 0.255, 0.13, SHO, n=18) + cyl((0, 0.82, 0), 0.19, 0.02, (170, 130, 40), n=18)
        F += cyl((0, 0.84, 0), 0.205, 0.17, CAP, n=18)
        F += cbox((0.285, 0.975, 0), (0.18, 0.025, 0.05), CAP) + cbox((0.365, 0.775, 0), (0.025, 0.225, 0.05), CAP) + cbox((0.31, 0.765, 0), (0.13, 0.025, 0.05), CAP)
        P = lambda x, y, rr: (rr * math.sin(x / rr), y, -rr * math.cos(x / rr))
        def seg(a, b, c, w=0.0035, rr=r + 0.003):
            dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy) or 1; nx, ny = -dy / n * w, dx / n * w
            return [([P(a[0] + nx, a[1] + ny, rr), P(b[0] + nx, b[1] + ny, rr), P(b[0] - nx, b[1] - ny, rr), P(a[0] - nx, a[1] - ny, rr)], c + (0.05,))]
        for x, y, L, a in ((-0.06, 0.06, 0.15, 0.4), (0.04, 0.1, 0.16, 1.2), (-0.05, 0.25, 0.17, 1.9), (0.02, 0.27, 0.16, 0.9), (0.06, 0.42, 0.13, 2.6), (-0.1, 0.6, 0.14, 0.3), (0.03, 0.62, 0.13, 0.1),
                           (-0.36, 0.05, 0.15, 0.9), (0.3, 0.04, 0.16, 1.0), (0.42, 0.25, 0.16, 1.4), (-0.46, 0.3, 0.16, 1.5), (0.36, 0.6, 0.13, 0.2), (-0.42, 0.6, 0.13, 0.4), (0.6, 0.1, 0.18, 1.1), (-0.65, 0.12, 0.18, 1.3)):
            F += _leaf(x, y, L, a, CREAM, seg)
        for s in (-1, 1):           # mango-shaped windows with their stem slit
            xc = s * 0.215; F += _wrap(xc - 0.028, 0.46, xc + 0.028, 0.69, r + 0.004, (70, 50, 30), 0.15) + _wrap(xc - 0.02, 0.45, xc + 0.02, 0.69, r + 0.005, LIME, 0.155)
            n = 14
            for grow, bias in ((0.012, 0.15), (0.0, 0.165)):
                for j in range(n):
                    k = (j + 0.5) / n; w = 0.078 * math.sin(math.pi * min(1, (k * 0.9 + 0.07))) ** 0.7 + grow; cx = xc - s * 0.015 * math.cos(k * 3)
                    y0, y1 = 0.17 + 0.3 * j / n - (grow if j == 0 else 0), 0.17 + 0.3 * (j + 1) / n + 0.001
                    F += _wrap(cx - w, y0, cx + w, y1, r + 0.006, (70, 50, 30) if grow else _mango_col(k), bias)
        F += [(pts, c + (0.2,)) for pts, c in cyl((0, 0.475, 0), r + 0.016, 0.105, LIME, n=18, cap=False)]
        F += _text_quads("GO MANGO", 0.05, GOLDT, lambda a, b, c, d, q: _wrap(a + 0.075, b + 0.5, c + 0.075, d + 0.5, r + 0.02, q, 0.27))
        F += _text_quads("ODYSSEY", 0.026, GOLDT, lambda a, b, c, d, q: _wrap(a - 0.19, b + 0.512, c - 0.19, d + 0.512, r + 0.02, q, 0.27), 16)
        F = [(pts, c if len(c) > 3 else tuple(c) + (0.0,)) for pts, c in F]      # smooth: silhouette + ink rings only
        for y, rr in ((0.475, r + 0.018), (0.58, r + 0.018), (0.69, r + 0.002), (0.82, 0.257), (0.84, 0.207), (1.01, 0.207)):
            F += _wrap(-rr * 1.5, y - 0.005, rr * 1.5, y + 0.005, rr, INK, 0.24)
    elif name == "mangobox":        # its yellow carton
        F += cbox((0, 0, 0), (0.75, 1.1, 0.3), (255, 206, 10))
        z = -0.156; fl = lambda a, b, c, d, q: [([(a, b, z), (c, b, z), (c, d, z), (a, d, z)], q + (0.06,))]
        F += _text_quads("GO MANGO", 0.075, (190, 140, 20), lambda a, b, c, d, q: fl(a, b + 0.46, c, d + 0.46, q))
        F += _text_quads("O D Y S S E Y", 0.035, (190, 140, 20), lambda a, b, c, d, q: fl(a, b + 0.59, c, d + 0.59, q), 16)
        def seg(a, b, c, w=0.004):
            dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy) or 1; nx, ny = -dy / n * w, dx / n * w
            return [([(a[0] + nx, a[1] + ny, z), (b[0] + nx, b[1] + ny, z), (b[0] - nx, b[1] - ny, z), (a[0] - nx, a[1] - ny, z)], c + (0.05,))]
        for x, y, L, a in ((0.33, 1.05, 0.3, 3.5), (0.34, 1.0, 0.34, 3.9), (0.3, 1.02, 0.36, 4.3), (-0.35, 0.05, 0.28, 0.2), (-0.35, 0.06, 0.26, 0.7), (-0.36, 0.1, 0.2, 1.2)):
            F += _leaf(x, y, L, a, (40, 32, 10), seg)
    elif name == "mango":
        n, m = 14, 9
        def P(i, j):
            th, ph = math.pi * j / m, 2 * math.pi * i / n; y = math.cos(th); rr = 0.36 * math.sin(th) * (1.1 - 0.15 * y)
            return (rr * math.cos(ph) + 0.1 * y * y * (1 if y < 0 else -0.6), 0.48 + 0.48 * y, rr * math.sin(ph) * 0.85)
        for i in range(n):
            for j in range(m):
                F.append(([P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)], _mix(_mango_col(1 - (j + 0.5) / m), (235, 80, 50), 0.35 if i in (7, 8, 9) else 0.0) + (0.0,)))
        F += cyl((-0.06, 0.93, 0), 0.025, 0.14, (110, 80, 45), n=5) + _rotz(blob((0.12, 1.02, 0), 0.16, (80, 165, 60), n=7, m=3, squash=0.25, jag=0.0), 0.35, (-0.06, 1.0, 0))
    elif name == "ginger":
        c = col or (222, 178, 112)
        for x, y, rr, q in ((0, 0.4, 0.26, 1), (-0.32, 0.46, 0.2, 0.9), (0.32, 0.38, 0.2, 0.9), (0.12, 0.66, 0.16, 1.2), (-0.36, 0.7, 0.13, 1.2), (0.5, 0.52, 0.13, 1.1), (-0.12, 0.2, 0.15, 1)):
            F += _part(blob((x, y, 0), rr, c, n=12, m=8, squash=q, jag=0.08, seed=int(abs(x) * 50) + 1), int(x * 100) + 200)
        F += cyl((0.56, 0.5, -0.02), 0.09, 0.05, (250, 225, 130), n=9, axis="x")
    elif name == "pinkpepper":
        for x, y, z in ((0, 0.2, 0), (-0.28, 0.16, 0.05), (0.28, 0.17, 0), (-0.14, 0.45, 0), (0.15, 0.46, 0.03), (0, 0.7, 0)):
            F += _part(sphere((x, y, z), 0.16, col or (240, 105, 135), n=12, m=8), int(x * 100 + y * 1000) + 200) + sphere((x, y + 0.14, z - 0.05), 0.03, (120, 50, 50), n=5, m=3)
    elif name == "vanilla":
        for k in range(3): F += _rotz(cyl((0.05 * k, 0.0, 0.05), 0.03, 0.95, (70, 42, 26), n=6, r2=0.018), 0.25 - 0.25 * k, (0, 0, 0))
        for k in range(6):      # broad petals, three behind and three in front
            a = k * math.pi / 3 + 0.5; z = -0.08 - 0.05 * (k % 2); L = 0.46 if k % 2 else 0.5; w = 0.15 if k % 2 else 0.11
            pt = lambda u, v: (u * math.cos(a) - v * math.sin(a), 0.5 + u * math.sin(a) + v * math.cos(a), z - 0.05 * u)
            F += _part([([pt(0, 0)] + [pt(L * q, w * math.sin(math.pi * q ** 0.8)) for q in (0.2, 0.4, 0.6, 0.8, 1.0)] + [pt(L * q, -w * math.sin(math.pi * q ** 0.8)) for q in (0.8, 0.6, 0.4, 0.2)], (255, 250, 222) if k % 2 else (246, 236, 190))], k + 1)
        F += _part(cone((0, 0.5, -0.16), 0.13, 0.02, (255, 214, 90), n=12), 8) + _part(sphere((0, 0.5, -0.2), 0.1, (250, 196, 60), n=12, m=7), 9)
    elif name == "tonka":
        for x, y, a in ((-0.16, 0.3, 0.5), (0.18, 0.34, -0.4)): F += _part(_rotz(blob((x, y, 0), 0.15, col or (112, 70, 50), n=12, m=8, squash=2.1, jag=0.12, seed=4), a, (x, y, 0)), int(x * 100) + 200)
    elif name == "logs":
        for x, y in ((-0.27, 0.22), (0.27, 0.22), (0, 0.65)):
            F += cyl((x, y, -0.35), 0.24, 0.8, (134, 88, 54), n=11, axis="z") + _disc((x, y, 0), 0.19, (222, 178, 120), z=-0.36) + _disc((x, y, 0), 0.09, (190, 140, 86), z=-0.37)
    elif name == "amber":
        F += blob((0, 0.42, 0), 0.4, col or (240, 150, 30), n=8, m=5, jag=0.3, seed=6) + quad(-0.2, 0.5, -0.05, 0.62, -0.42, (255, 220, 130))
    elif name == "hazelnut":
        for x, y in ((-0.22, 0.24), (0.22, 0.24), (0, 0.58)): F += _part(sphere((x, y, 0), 0.22, col or (186, 116, 62), n=14, m=8), int(x * 100 + y * 1000) + 900) + _part([(q, c) for q, c in sphere((x, y + 0.13, -0.03), 0.165, (226, 188, 138), n=12, m=6, squash=0.7)], int(x * 100 + y * 1000) + 3000)
    elif name == "mangotree":
        F += cyl((0, 0, 0), 0.2, 1.7, (120, 82, 52), n=8, r2=0.13)
        for k, (x, y, z, rr) in enumerate(((0, 2.5, 0, 0.85), (-0.7, 2.15, 0.1, 0.6), (0.7, 2.2, 0, 0.62), (0.1, 3.0, 0.2, 0.6))): F += blob((x, y, z), rr, (62, 140 + 8 * k, 58), n=9, m=6, squash=0.8, jag=0.22, seed=k + 3)
        fruit = scent_model("mango", {}, None)
        for x, y, z in ((-0.75, 1.35, -0.45), (-0.25, 1.6, -0.75), (0.4, 1.45, -0.6), (0.9, 1.5, -0.4), (-0.5, 2.1, -0.65), (0.45, 2.3, -0.85)):
            F += [([(a * 0.36 + x, b * 0.36 + y, c * 0.36 + z) for a, b, c in pts], q) for pts, q in fruit]
    return F
SCENT = ("mangoperfume", "mangobox", "mango", "ginger", "pinkpepper", "vanilla", "tonka", "logs", "amber", "hazelnut", "mangotree", "pedestal", "mangopalm", "lemonfruit", "lemontree",
         "torsobottle", "greentin", "cocopalm", "coconuts", "pina", "pinaplant", "irisflower", "cypress",
         "khamrah", "khamrahbox", "datepalm", "dates", "cinnamon", "nutmeg", "bergamot", "praline", "tuberose", "resin", "pond")
SILHOUETTE = ("mangoperfume", "mango")     # one ink contour around the whole object

EMOJI3D = {"🥭": "mango", "🖼": "frame", "🎟": "ticket", "📄": "paper", "📃": "paper", "📝": "note", "📜": "scroll", "🗺": "map", "⚪": "ball", "🥕": "carrot",
           "💍": "ring", "💊": "pill", "☕": "cup", "🎖": "medal", "🏅": "medal", "⛳": "flag", "💶": "bill", "💵": "bill", "🍅": "tomato", "💿": "disc", "📀": "disc",
           "📚": "books", "🥐": "croissant", "🎬": "clapper", "🍷": "wine", "🥔": "potato", "🗑": "trash", "⏰": "clock", "🎂": "cake",
           "🍟": "fries", "🚲": "bike", "📺": "tv", "🛒": "cart", "🔩": "bolt", "🥛": "milk", "🍌": "banana", "🥚": "egg", "🍙": "onigiri",
           "🛰": "satellite", "💰": "moneybag", "🧮": "abacus", "🖨": "printer", "🥁": "drum", "🎺": "trumpet", "🍯": "honey", "🧊": "ice",
           "💡": "bulb", "🥄": "spoon", "🍴": "fork", "✂": "scissors", "🧼": "soap", "🧻": "toilet", "🌾": "wheat", "🍎": "apple", "🍏": "greenapple", "🍑": "peach", "🍊": "orange", "🍋": "lemon", "🍐": "pear", "🧅": "onion", "🥥": "coconut",
           "🥝": "kiwi", "🍓": "strawberry", "🍒": "cherry", "🍇": "grapes", "🍉": "watermelon", "🍍": "pineapple", "🥑": "avocado", "🥦": "broccoli",
           "🌽": "corn", "🌶": "pepper", "🫑": "pepper", "🍆": "eggplant", "🥒": "cucumber", "🧄": "garlic", "🍄": "mushroom", "🥬": "lettuce", "🏠": "house", "🏡": "house"}

# ================================================================== animals (low-poly, facing +x, ~1 unit tall)
def _eyes(x, y, zr, r=0.045):
    F = []
    for s in (-1, 1):
        F += sphere((x, y, s * zr), r * 2.1, (250, 250, 250), n=7, m=4) + sphere((x + r * 0.9, y + r * 0.2, s * (zr + r * 1.3)), r * 1.15, (25, 25, 30), n=6, m=3)
    return F

def _legs(xs, zs, h, r, col):
    F = []
    for x in xs:
        for z in zs: F += cyl((x, 0, z), r, h, col, n=5)
    return F

def _quadruped(L, Hb, leg, hr, col, belly=None, ears="dog", tail=0.3, snout=None, ecol=None, neck=0.0):
    """Body length L, body height Hb, leg length, head radius hr."""
    F = _legs((-L * 0.32, L * 0.32), (-Hb * 0.28, Hb * 0.28), leg + 0.05, Hb * 0.11, col)
    by = leg + Hb / 2
    F += sphere((0, by, 0), L / 2, col, n=10, m=6, squash=Hb / L) if False else blob((0, by, 0), L / 2, col, n=10, m=6, squash=Hb / L, jag=0.0)
    F = [(([(x, y, z * (Hb * 0.9) / (L / 2) if False else z * 0.62 * Hb / (L / 2) * (L / 2) / max(1e-6, L / 2) ) for x, y, z in pts]), c) for pts, c in F] if False else F
    hx, hy = L / 2 + hr * 0.5, by + Hb * 0.35 + neck
    if neck: F += cyl((L * 0.4, by, 0), hr * 0.45, neck + Hb * 0.3, col, n=6)
    F += sphere((hx, hy, 0), hr, col, n=10, m=6)
    if snout: F += sphere((hx + hr * 0.85, hy - hr * 0.25, 0), hr * 0.5, snout, n=8, m=4, squash=0.8) + sphere((hx + hr * 1.3, hy - hr * 0.15, 0), hr * 0.14, (30, 30, 35), n=5, m=3)
    F += _eyes(hx + hr * 0.45, hy + hr * 0.25, hr * 0.62, hr * 0.16)
    ec = ecol or col
    if ears == "dog":
        for s in (-1, 1): F += blob((hx - hr * 0.2, hy + hr * 0.55, s * hr * 0.75), hr * 0.38, ec, n=6, m=3, squash=1.4, jag=0.0)
    elif ears == "cat":
        for s in (-1, 1): F += cone((hx - hr * 0.1, hy + hr * 0.6, s * hr * 0.5), hr * 0.35, hr * 0.7, ec, n=4)
    elif ears == "rabbit":
        for s in (-1, 1): F += blob((hx - hr * 0.3, hy + hr * 1.5, s * hr * 0.35), hr * 0.25, ec, n=6, m=4, squash=3.2, jag=0.0) + blob((hx - hr * 0.25, hy + hr * 1.5, s * hr * 0.42), hr * 0.13, (245, 170, 180), n=5, m=3, squash=3.4, jag=0.0)
    elif ears == "bear":
        for s in (-1, 1): F += sphere((hx - hr * 0.2, hy + hr * 0.75, s * hr * 0.6), hr * 0.3, ec, n=6, m=3)
    elif ears == "cow":
        for s in (-1, 1): F += cone((hx - hr * 0.1, hy + hr * 0.7, s * hr * 0.4), hr * 0.12, hr * 0.5, (240, 230, 210), n=4) + blob((hx - hr * 0.3, hy + hr * 0.3, s * hr * 1.0), hr * 0.3, ec, n=5, m=3, squash=0.6, jag=0.0)
    if tail: F += cyl((-L / 2 - tail * 0.8, by + Hb * 0.2, 0), Hb * 0.07, tail, col, n=5, axis="x") if tail > 0.15 else sphere((-L / 2, by + Hb * 0.15, 0), Hb * 0.22, (250, 250, 250), n=6, m=3)
    if belly: F += blob((0, by - Hb * 0.1, 0), L * 0.38, belly, n=8, m=4, squash=Hb / L * 0.9, jag=0.0)
    return F

def _bird(col, body=0.38, leg=0.3, beak=(250, 170, 40), wing=None, neck=0.0, tall=False, flying=False):
    F = [] if flying else _legs((0.0,), (-0.08, 0.08), leg + 0.05, 0.025, (240, 150, 50))
    by = leg + body * 0.8
    F += blob((0, by, 0), body, col, n=10, m=6, squash=0.8, jag=0.0)
    hx, hy, hr = body * 0.9, by + body * 0.6 + neck, body * 0.5
    if neck: F += cyl((body * 0.6, by, 0), body * 0.18, neck + body * 0.4, col, n=6)
    F += sphere((hx, hy, 0), hr, col, n=8, m=5) + _eyes(hx + hr * 0.4, hy + hr * 0.2, hr * 0.6, hr * 0.17)
    F += cyl((hx + hr * 0.8, hy - hr * 0.1, 0), hr * 0.25, hr * 0.7, beak, n=5, axis="x", r2=0.01)
    wc = wing or tuple(int(v * 0.85) for v in col)
    for s in (-1, 1):
        if flying: F += [([(-body * 0.4, by + body * 0.3, s * body * 0.5), (body * 0.4, by + body * 0.3, s * body * 0.5), (0.0, by + body * 1.1, s * body * 1.6)], wc)]
        else: F += blob((-body * 0.15, by + body * 0.05, s * body * 0.7), body * 0.55, wc, n=6, m=3, squash=0.6, jag=0.0)
    F += [([(-body * 0.8, by, 0), (-body * 1.5, by + body * 0.4, -0.1), (-body * 1.5, by + body * 0.4, 0.1)], wc)]
    return F

def animal_model(name, opt):
    col = _hex(opt.get("color"), None)
    if name == "dog": return _quadruped(0.9, 0.42, 0.32, 0.25, col or (200, 140, 80), ears="dog", ecol=(140, 90, 50), tail=0.3, snout=(220, 170, 120))
    if name == "cat": return _quadruped(0.8, 0.36, 0.28, 0.22, col or (240, 160, 70), ears="cat", tail=0.45, belly=(250, 230, 200))
    if name == "rabbit": return _quadruped(0.6, 0.42, 0.12, 0.2, col or (235, 235, 240), ears="rabbit", tail=0.1, snout=(250, 220, 225))
    if name == "brownbear": return _quadruped(1.2, 0.7, 0.4, 0.32, col or (125, 82, 50), ears="bear", tail=0.1, snout=(196, 150, 105))
    if name == "bear": return _quadruped(1.2, 0.7, 0.4, 0.32, col or (245, 245, 250), ears="bear", tail=0.1, snout=(250, 250, 250))
    if name == "pig": return _quadruped(0.95, 0.55, 0.22, 0.26, col or (245, 175, 185), ears="cat", tail=0.12, snout=(240, 150, 165))
    if name == "cow": return _quadruped(1.3, 0.6, 0.5, 0.28, col or (250, 250, 250), ears="cow", ecol=(60, 50, 50), tail=0.5, snout=(240, 190, 190), belly=(60, 50, 50))
    if name == "sheep": return _quadruped(0.9, 0.55, 0.3, 0.2, col or (245, 245, 235), ears="cow", ecol=(60, 55, 55), tail=0.1, snout=(70, 60, 60))
    if name == "horse": return _quadruped(1.3, 0.55, 0.7, 0.24, col or (150, 95, 55), ears="cat", tail=0.55, snout=(130, 80, 45), neck=0.35)
    if name == "mouse": return _quadruped(0.5, 0.26, 0.06, 0.15, col or (170, 170, 175), ears="bear", ecol=(240, 180, 190), tail=0.45)
    if name == "bird": return _bird(col or (90, 160, 230))
    if name == "dove": return _bird(col or (245, 245, 250), wing=(225, 228, 235), flying=bool(opt.get("flying", True)))
    if name == "chicken": return _bird(col or (250, 250, 245), beak=(250, 180, 40)) + cone((0.42, 0.95, 0), 0.06, 0.12, (220, 40, 40), n=4)
    if name == "emu": return _bird(col or (110, 90, 70), body=0.45, leg=0.7, beak=(60, 50, 45), neck=0.45)
    if name == "penguin": return _bird(col or (35, 35, 45), body=0.4, leg=0.08, beak=(250, 160, 40), neck=0.15) + blob((0.12, 0.42, 0), 0.3, (250, 250, 250), n=8, m=4, squash=1.2, jag=0.0)
    if name == "fish":
        c = col or (250, 140, 50)
        F = blob((0, 0.5, 0), 0.4, c, n=10, m=6, squash=0.6, jag=0.0) + [([(-0.35, 0.5, 0), (-0.7, 0.75, 0), (-0.7, 0.25, 0)], c)]
        return F + _eyes(0.25, 0.58, 0.12, 0.05)
    if name == "turtle":
        F = _legs((-0.25, 0.25), (-0.22, 0.22), 0.15, 0.08, (120, 170, 90))
        F += blob((0, 0.15, 0), 0.45, col or (70, 120, 60), n=10, m=5, squash=0.6, jag=0.0) + sphere((0.5, 0.25, 0), 0.15, (120, 170, 90), n=8, m=4)
        return F + _eyes(0.58, 0.3, 0.09, 0.03)
    return None

ANIMAL3D = {"🐕": "dog", "🐶": "dog", "🦮": "dog", "🐈": "cat", "🐱": "cat", "🐰": "rabbit", "🐇": "rabbit", "🐻‍❄": "bear", "🐻": "brownbear",
            "🐖": "pig", "🐷": "pig", "🐄": "cow", "🐮": "cow", "🐑": "sheep", "🐎": "horse", "🐴": "horse", "🐁": "mouse", "🐭": "mouse",
            "🐦": "bird", "🕊": "dove", "🐔": "chicken", "🐓": "chicken", "🐧": "penguin", "🐟": "fish", "🐠": "fish", "🐢": "turtle"}

# ================================================================== 2D characters
OUTFITS = {
    "man":        dict(skin=(236, 184, 140), hair=(70, 45, 30), style="short", top=(70, 120, 190), bottom=(50, 55, 80)),
    "woman":      dict(skin=(240, 192, 150), hair=(110, 60, 35), style="long", top=(210, 80, 110), bottom=(60, 60, 90), dress=True),
    "kid":        dict(skin=(244, 196, 150), hair=(60, 40, 25), style="short", top=(240, 170, 40), bottom=(60, 90, 160), kid=True),
    "girl":       dict(skin=(244, 196, 150), hair=(140, 80, 40), style="ponytail", top=(150, 90, 200), bottom=(60, 60, 110), kid=True, dress=True),
    "oldman":     dict(skin=(232, 182, 146), hair=(220, 220, 225), style="bald", top=(140, 120, 100), bottom=(80, 75, 70), mustache=True, glasses=True),
    "oldwoman":   dict(skin=(236, 190, 156), hair=(225, 225, 230), style="bun", top=(160, 110, 170), bottom=(90, 80, 110), dress=True, glasses=True),
    "sailor":     dict(skin=(232, 180, 136), hair=(60, 40, 28), style="short", top=(245, 245, 250), stripes=(40, 70, 150), bottom=(40, 60, 120), hat="sailor"),
    "captain":    dict(skin=(232, 180, 136), hair=(230, 230, 230), style="short", top=(30, 40, 80), bottom=(30, 40, 80), hat="captain", beard=True, buttons=True),
    "cook":       dict(skin=(230, 175, 130), hair=(50, 35, 25), style="short", top=(250, 250, 250), bottom=(70, 70, 80), hat="chef", apron=True),
    "chef":       dict(skin=(230, 175, 130), hair=(50, 35, 25), style="short", top=(250, 250, 250), bottom=(70, 70, 80), hat="chef", apron=True),
    "soldier":    dict(skin=(226, 176, 132), hair=(50, 40, 30), style="short", top=(95, 110, 70), bottom=(85, 98, 62), hat="helmet"),
    "officer":    dict(skin=(232, 182, 140), hair=(80, 60, 40), style="short", top=(80, 80, 60), bottom=(70, 70, 55), hat="cap", mustache=True, buttons=True),
    "pilot":      dict(skin=(232, 182, 140), hair=(80, 55, 35), style="short", top=(40, 50, 90), bottom=(40, 50, 90), hat="captain"),
    "stewardess": dict(skin=(240, 192, 150), hair=(60, 40, 30), style="bun", top=(40, 70, 140), bottom=(40, 70, 140), dress=True, hat="pillbox"),
    "nurse":      dict(skin=(240, 192, 150), hair=(110, 70, 40), style="bun", top=(245, 245, 250), bottom=(245, 245, 250), dress=True, hat="nurse"),
    "doctor":     dict(skin=(234, 184, 142), hair=(90, 70, 50), style="short", top=(250, 250, 252), bottom=(70, 80, 100), glasses=True, buttons=True),
    "scientist":  dict(skin=(234, 184, 142), hair=(200, 200, 205), style="wild", top=(250, 250, 252), bottom=(70, 80, 100), glasses=True),
    "astronaut":  dict(skin=(236, 186, 142), hair=(70, 50, 35), style="short", top=(240, 240, 245), bottom=(240, 240, 245), helmet=True),
    "fisherman":  dict(skin=(214, 160, 116), hair=(50, 35, 25), style="short", top=(240, 200, 60), bottom=(60, 80, 110), hat="beanie", beard=True),
    "prisoner":   dict(skin=(232, 180, 136), hair=(60, 45, 30), style="short", top=(245, 245, 245), stripes=(30, 30, 35), bottom=(245, 245, 245), stripes_b=True),
    "guard":      dict(skin=(226, 176, 132), hair=(50, 40, 30), style="short", top=(50, 60, 90), bottom=(40, 45, 70), hat="cap", buttons=True),
    "noble":      dict(skin=(240, 196, 160), hair=(235, 235, 240), style="wig", top=(140, 40, 60), bottom=(60, 40, 50), buttons=True),
    "emperor":    dict(skin=(238, 190, 150), hair=(50, 40, 30), style="short", top=(40, 60, 120), bottom=(240, 240, 235), hat="bicorne", buttons=True),
    "farmer":     dict(skin=(226, 170, 124), hair=(110, 75, 40), style="short", top=(200, 70, 60), bottom=(60, 90, 160), hat="straw", overalls=True),
    "student":    dict(skin=(238, 188, 146), hair=(40, 30, 25), style="short", top=(90, 150, 90), bottom=(70, 70, 90), glasses=True),
    "teacher":    dict(skin=(236, 186, 144), hair=(120, 100, 80), style="short", top=(150, 110, 80), bottom=(70, 60, 50), glasses=True, mustache=True),
    "diver":      dict(skin=(232, 180, 136), hair=(40, 40, 40), style="short", top=(30, 30, 40), bottom=(30, 30, 40), mask=True),
    "ranger":     dict(skin=(226, 176, 132), hair=(80, 60, 40), style="short", top=(150, 130, 80), bottom=(90, 85, 60), hat="ranger"),
    "businessman":dict(skin=(236, 186, 144), hair=(50, 40, 30), style="short", top=(50, 55, 70), bottom=(50, 55, 70), tie=True, buttons=True),
    "lawyer":     dict(skin=(236, 186, 144), hair=(70, 60, 50), style="short", top=(50, 55, 70), bottom=(50, 55, 70), tie=True, glasses=True),
}

ARMS = {  # (shoulder, elbow) angles in degrees, 0 = straight down, positive = outwards/up
    "idle": ((12, 5), (12, 5)), "walk": ((10, 5), (10, 5)), "wave": ((15, 5), (150, 160)), "point": ((85, 90), (15, 8)),
    "cheer": ((150, 165), (150, 165)), "shock": ((60, 130), (60, 130)), "think": ((15, 5), (40, 150)),
    "shrug": ((70, 120), (70, 120)), "sit": ((20, 40), (20, 40)), "lie": ((12, 5), (12, 5)), "swim": ((120, 140), (120, 140)),
    "fall": ((140, 160), (110, 130)), "carry": ((40, 95), (40, 95)), "sad": ((8, 3), (8, 3)),
}

class Person:
    def __init__(self, spec):
        o = dict(OUTFITS.get(spec.get("who", "man"), OUTFITS["man"]))
        for k in ("skin", "hair", "top", "bottom"):
            if spec.get(k if k != "top" else "shirt") or spec.get(k): o[k] = _hex(spec.get(k if k != "top" else "shirt") or spec.get(k), o[k])
        for k in ("beard", "hat", "style", "glasses", "tie"):
            if k in spec: o[k] = spec[k]
        self.o = o; self.seed = hash(spec.get("who", "")) % 7

    def render(self, s, pose, t, moving=False, face=1, wet=False):
        """RGBA, s = head radius in px; canvas 6s x 7.2s; feet at (3s, 6.6s)."""
        o = self.o; Q = 2; s0 = s; s = s * Q; kid = o.get("kid")
        Wc, Hc = int(6 * s), int(7.2 * s)
        im = Image.new("RGBA", (max(2, Wc), max(2, Hc)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        ow = max(2, int(s * 0.1)); hx = 3 * s
        body_len = 2.1 if kid else 2.45; leg = 1.25 if kid else 1.6
        feet = 6.6 * s; hip = feet - leg * s; top = hip - body_len * s; hy = top - 0.95 * s
        bob = abs(math.sin(t * 7)) * s * 0.08 if moving else math.sin(t * 2.2 + self.seed) * s * 0.02
        hy -= bob; top -= bob; hip -= bob
        skin, top_c, bot = o["skin"], o["top"], o["bottom"]
        # legs
        for sg in (-1, 1):
            sw = math.sin(t * 7 + (0 if sg < 0 else math.pi)) * 0.45 if moving else 0
            if pose == "sit": sw = -1.1
            lx = hx + sg * s * 0.33
            fx, fy = lx + math.sin(sw) * leg * s * face, hip + math.cos(sw) * leg * s
            if pose == "sit": fx, fy = lx + face * leg * s * 0.9, hip + s * 0.1
            d.line([lx, hip, fx, fy], fill=INK, width=max(2, int(s * 0.13)))          # stick legs (cel style)
            d.ellipse([fx - s * 0.2 + face * s * 0.08, fy - s * 0.07, fx + s * 0.2 + face * s * 0.08, fy + s * 0.11], fill=INK)
        # body
        if o.get("dress"):
            d.polygon([(hx - s * 0.62, top + s * 0.05), (hx + s * 0.62, top + s * 0.05), (hx + s * 0.95, hip + s * 0.35), (hx - s * 0.95, hip + s * 0.35)], fill=top_c, outline=INK)
        d.rounded_rectangle([hx - s * 0.7, top, hx + s * 0.7, hip + s * 0.1], s * 0.35, fill=top_c, outline=INK, width=ow)
        if o.get("stripes"):
            for k in range(1, 6):
                y = top + (hip - top) * k / 6; d.line([hx - s * 0.66, y, hx + s * 0.66, y], fill=o["stripes"], width=max(1, int(s * 0.09)))
        if o.get("apron"): d.rounded_rectangle([hx - s * 0.45, top + s * 0.5, hx + s * 0.45, hip + s * 0.3], s * 0.1, fill=(255, 255, 255), outline=INK, width=max(1, ow // 2))
        if o.get("overalls"): d.rounded_rectangle([hx - s * 0.5, top + s * 0.6, hx + s * 0.5, hip + s * 0.1], s * 0.1, fill=bot, outline=INK, width=max(1, ow // 2))
        if o.get("tie"):
            d.polygon([(hx, top + s * 0.1), (hx - s * 0.12, top + s * 0.25), (hx, top + s * 1.2), (hx + s * 0.12, top + s * 0.25)], fill=(180, 40, 50))
            d.polygon([(hx - s * 0.32, top), (hx, top + s * 0.4), (hx + s * 0.32, top)], fill=(250, 250, 250))
        if o.get("buttons"):
            for k in range(3): d.ellipse([hx - s * 0.06, top + s * (0.5 + 0.45 * k) - s * 0.06, hx + s * 0.06, top + s * (0.5 + 0.45 * k) + s * 0.06], fill=(230, 200, 90))
        if o.get("sailor_collar") or o.get("hat") == "sailor":
            d.polygon([(hx - s * 0.6, top + s * 0.05), (hx, top + s * 0.55), (hx + s * 0.6, top + s * 0.05)], fill=o.get("stripes", (40, 70, 150)))
        # arms
        sa = ARMS.get(pose, ARMS["idle"])
        for side, (a1, a2) in zip((-1, 1), sa):
            if moving and pose in ("walk", "idle"): a1 = 10 + 25 * math.sin(t * 7 + (0 if side > 0 else math.pi)); a2 = a1 + 8
            if pose == "wave" and side == 1: a2 += 20 * math.sin(t * 9)
            if pose == "cheer": a1 += 8 * math.sin(t * 7 + side); a2 += 10 * math.sin(t * 7 + side)
            if pose == "swim": a1 += 50 * math.sin(t * 5 + side * 1.5); a2 = a1 + 10
            if pose == "shock": a2 += 6 * math.sin(t * 14)
            sd = side * face if pose == "point" else side
            shx, shy = hx + sd * s * 0.62, top + s * 0.3
            r1, r2 = math.radians(a1), math.radians(a2)
            ex, ey = shx + sd * math.sin(r1) * s * 0.85, shy + math.cos(r1) * s * 0.85
            px, py = ex + sd * math.sin(r2) * s * 0.75, ey + math.cos(r2) * s * 0.75
            d.line([shx, shy, ex, ey, px, py], fill=INK, width=max(2, int(s * 0.12)), joint="curve")   # stick arms
            d.ellipse([px - s * 0.1, py - s * 0.1, px + s * 0.1, py + s * 0.1], fill=INK)
        # head
        r = s * (1.2 if kid else 1.15)
        hair = o["hair"]; st = o.get("style")
        if st == "long": d.rounded_rectangle([hx - r * 0.98, hy - r * 0.6, hx + r * 0.98, hy + r * 1.25], r * 0.5, fill=hair, outline=INK, width=ow)
        if st == "ponytail": d.ellipse([hx - face * r * 1.4 - r * 0.4, hy - r * 0.2, hx - face * r * 1.4 + r * 0.4, hy + r * 0.9], fill=hair, outline=INK, width=ow)
        if st == "bun": d.ellipse([hx - r * 0.38, hy - r * 1.45, hx + r * 0.38, hy - r * 0.7], fill=hair, outline=INK, width=ow)
        if st == "wild":
            for a in range(9):
                aa = math.pi * (0.9 + 1.2 * a / 8); d.ellipse([hx + math.cos(aa) * r * 0.9 - r * 0.32, hy + math.sin(aa) * r * 0.9 - r * 0.32, hx + math.cos(aa) * r * 0.9 + r * 0.32, hy + math.sin(aa) * r * 0.9 + r * 0.32], fill=hair, outline=INK, width=ow)
        if st == "wig":
            for sg in (-1, 1): d.ellipse([hx + sg * r * 0.95 - r * 0.35, hy - r * 0.2, hx + sg * r * 0.95 + r * 0.35, hy + r * 0.6], fill=hair, outline=INK, width=ow)
        d.ellipse([hx - r * 0.9, hy - r * 0.9, hx + r * 0.9, hy + r * 0.9], fill=skin, outline=INK, width=ow)
        if st in ("short", "long", "ponytail", "bun", "wig", "wild"):
            d.chord([hx - r * 0.92, hy - r * 0.95, hx + r * 0.92, hy + r * 0.25], 180, 360, fill=hair, outline=INK, width=ow)
        if st == "bald":
            for sg in (-1, 1): d.chord([hx + sg * r * 0.7 - r * 0.3, hy - r * 0.3, hx + sg * r * 0.7 + r * 0.3, hy + r * 0.3], 90 if sg > 0 else -90, 270 if sg > 0 else 90, fill=hair)
        ex0 = hx + face * r * 0.18
        for sg in (-1, 1):
            ex, ey = ex0 + sg * r * 0.32, hy + r * 0.05
            blink = (t + self.seed) % 3.3 < 0.12
            if pose == "shock" and not blink: d.ellipse([ex - r * 0.13, ey - r * 0.17, ex + r * 0.13, ey + r * 0.17], fill=(255, 255, 255), outline=INK, width=ow); d.ellipse([ex - r * 0.06, ey - r * 0.06, ex + r * 0.06, ey + r * 0.06], fill=INK)
            elif blink or pose == "lie": d.line([ex - r * 0.1, ey, ex + r * 0.1, ey], fill=INK, width=max(1, int(r * 0.07)))
            else: d.ellipse([ex - r * 0.08, ey - r * 0.11, ex + r * 0.08, ey + r * 0.11], fill=INK)
            bt = 0.05 if pose in ("sad", "think") else (-0.04 if pose in ("shock", "cheer") else 0.0)
            d.line([ex - r * 0.15, ey - r * (0.3 - sg * bt), ex + r * 0.15, ey - r * (0.3 + sg * bt)], fill=INK, width=max(2, int(r * 0.09)))
            if o.get("glasses"): d.ellipse([ex - r * 0.22, ey - r * 0.22, ex + r * 0.22, ey + r * 0.22], outline=INK, width=max(1, int(r * 0.06)))
        for sg in (-1, 1): d.ellipse([ex0 + sg * r * 0.55 - r * 0.13, hy + r * 0.35 - r * 0.07, ex0 + sg * r * 0.55 + r * 0.13, hy + r * 0.35 + r * 0.07], fill=(240, 140, 130, 140))
        my = hy + r * 0.48
        if o.get("beard"): d.chord([hx - r * 0.85, hy - r * 0.2, hx + r * 0.85, hy + r * 1.05], 0, 180, fill=hair, outline=INK, width=ow)
        if pose in ("shock", "cheer", "fall"): d.ellipse([ex0 - r * 0.13, my - r * 0.1, ex0 + r * 0.13, my + r * 0.18], fill=(120, 30, 40), outline=INK, width=ow)
        elif pose in ("sad", "think"): d.arc([ex0 - r * 0.2, my, ex0 + r * 0.2, my + r * 0.25], 200, 340, fill=INK, width=max(1, int(r * 0.07)))
        else: d.arc([ex0 - r * 0.22, my - r * 0.18, ex0 + r * 0.22, my + r * 0.12], 20, 160, fill=INK, width=max(1, int(r * 0.07)))
        if o.get("mustache"): d.chord([ex0 - r * 0.3, my - r * 0.22, ex0 + r * 0.3, my + r * 0.05], 180, 360, fill=hair)
        # hats
        h = o.get("hat")
        if h == "sailor": d.chord([hx - r * 0.85, hy - r * 1.2, hx + r * 0.85, hy - r * 0.2], 180, 360, fill=(250, 250, 250), outline=INK, width=ow); d.rectangle([hx - r * 0.9, hy - r * 0.75, hx + r * 0.9, hy - r * 0.55], fill=(250, 250, 250), outline=INK, width=ow)
        elif h in ("captain", "cap"):
            c1 = (30, 40, 80) if h == "captain" else top_c
            d.rounded_rectangle([hx - r * 0.95, hy - r * 1.3, hx + r * 0.95, hy - r * 0.6], r * 0.2, fill=(250, 250, 250) if h == "captain" else c1, outline=INK, width=ow)
            d.rectangle([hx - r * 0.95, hy - r * 0.8, hx + r * 0.95, hy - r * 0.55], fill=c1, outline=INK, width=ow)
            d.chord([hx + face * r * 0.3 - r * 0.7, hy - r * 0.75, hx + face * r * 0.3 + r * 0.7, hy - r * 0.35], 0, 180, fill=(20, 20, 30))
        elif h == "chef": d.rounded_rectangle([hx - r * 0.7, hy - r * 2.0, hx + r * 0.7, hy - r * 0.6], r * 0.5, fill=(255, 255, 255), outline=INK, width=ow)
        elif h == "helmet": d.chord([hx - r * 1.05, hy - r * 1.15, hx + r * 1.05, hy + r * 0.4], 180, 360, fill=top_c, outline=INK, width=ow)
        elif h == "beanie": d.chord([hx - r * 0.95, hy - r * 1.25, hx + r * 0.95, hy + r * 0.1], 180, 360, fill=(200, 60, 50), outline=INK, width=ow)
        elif h == "straw": d.ellipse([hx - r * 1.5, hy - r * 0.95, hx + r * 1.5, hy - r * 0.55], fill=(235, 200, 110), outline=INK, width=ow); d.chord([hx - r * 0.75, hy - r * 1.5, hx + r * 0.75, hy - r * 0.4], 180, 360, fill=(235, 200, 110), outline=INK, width=ow)
        elif h == "ranger": d.ellipse([hx - r * 1.5, hy - r * 0.95, hx + r * 1.5, hy - r * 0.55], fill=(140, 110, 70), outline=INK, width=ow); d.rounded_rectangle([hx - r * 0.7, hy - r * 1.6, hx + r * 0.7, hy - r * 0.7], r * 0.3, fill=(140, 110, 70), outline=INK, width=ow)
        elif h == "bicorne": d.chord([hx - r * 1.7, hy - r * 1.55, hx + r * 1.7, hy - r * 0.25], 180, 360, fill=(25, 25, 30), outline=INK, width=ow); d.ellipse([hx - r * 0.18, hy - r * 1.3, hx + r * 0.18, hy - r * 0.95], fill=(220, 40, 50))
        elif h == "pillbox": d.rounded_rectangle([hx - r * 0.5, hy - r * 1.25, hx + r * 0.5, hy - r * 0.8], r * 0.1, fill=top_c, outline=INK, width=ow)
        elif h == "nurse": d.rounded_rectangle([hx - r * 0.6, hy - r * 1.3, hx + r * 0.6, hy - r * 0.8], r * 0.1, fill=(255, 255, 255), outline=INK, width=ow); d.line([hx, hy - r * 1.22, hx, hy - r * 0.88], fill=(220, 40, 40), width=max(1, int(r * 0.1))); d.line([hx - r * 0.17, hy - r * 1.05, hx + r * 0.17, hy - r * 1.05], fill=(220, 40, 40), width=max(1, int(r * 0.1)))
        if o.get("helmet"):
            d.ellipse([hx - r * 1.35, hy - r * 1.35, hx + r * 1.35, hy + r * 1.35], fill=(180, 220, 255, 50), outline=(240, 245, 255), width=max(2, int(r * 0.1)))
        if o.get("mask"):
            d.rounded_rectangle([ex0 - r * 0.7, hy - r * 0.35, ex0 + r * 0.7, hy + r * 0.3], r * 0.2, fill=(150, 200, 230, 160), outline=INK, width=ow)
        im = im.resize((max(1, int(Wc / Q)), max(1, int(Hc / Q))), Image.LANCZOS)
        if pose == "lie": im = im.rotate(90 * face, expand=True)
        if pose == "fall": im = im.rotate(-25 * face + 10 * math.sin(t * 3), expand=True, resample=Image.BICUBIC)
        if pose == "swim": im = im.rotate(70 * face, expand=True, resample=Image.BICUBIC)
        return im

_emoji_cache = {}
def emoji(ch, px):
    px = max(8, int(px)); px -= px % 4
    key = (ch, px)
    if key not in _emoji_cache:
        if len(_emoji_cache) > 300: _emoji_cache.clear()
        _emoji_cache[key] = mo.emoji_img(ch, px).convert("RGBA")
    return _emoji_cache[key]

# ================================================================== the scene
def p_small(pts):   # thick contour only on faces that are big on screen (far fruit gets a thin one)
    return max(q[0] for q in pts) - min(q[0] for q in pts) > 9 or max(q[1] for q in pts) - min(q[1] for q in pts) > 9

def _ease(k): return mo.ease_out_cubic(min(1.0, max(0.0, k)))
def _smooth(k): k = min(1.0, max(0.0, k)); return k * k * (3 - 2 * k)

class Story:
    def __init__(self, spec, W, H, start, dur, fps=30, title=None, seed=0):
        self.sp, self.W, self.H, self.start, self.dur, self.fps = spec, W, H, start, dur, fps
        self.set = SETS.get(spec.get("set", "field"), SETS["field"]); self.setname = spec.get("set", "field")
        if self.set.get("minimal") and spec.get("wall"):      # one plain colour for the whole minimalist room
            w = _hex(spec["wall"], None); self.set = dict(self.set, room=(w, _mix(w, (0, 0, 0), 0.05)), gcol=_mix(w, (90, 60, 40), 0.16))
        self.f = H * 0.62 if H > W else W * 0.62
        rng = random.Random(seed + 17)
        self.props = []
        for p in spec.get("props", []):
            faces = model(p.get("m", "crate"), p, rng)
            self.props.append((p, faces))
        # scenery fillers
        if self.set.get("trees"):
            for k in range(14):
                x, z = rng.uniform(-18, 18), rng.uniform(6, 30)
                if abs(x) < 3 and z < 12: continue
                self.props.append(({"m": "pine", "at": [x, 0, z], "scale": rng.uniform(1.2, 2.2)}, model("pine", {}, rng)))
        if self.setname in ("city", "city_night") and spec.get("skyline", True):
            for k in range(12):
                side = -1 if k % 2 else 1; x = side * rng.uniform(6, 9); z = 4 + (k // 2) * 4.2 + rng.uniform(-0.5, 0.5)
                self.props.append(({"m": "building", "at": [x, 0, z], "yaw": 0}, model("building", {"lit": self.set.get("lit"), "h": rng.uniform(5, 13)}, rng)))
        self._extras = []
        if spec.get("dress", True): self._dress(spec, rng)
        self.people = [(a, Person(a)) for a in self._extras]
        for a in spec.get("actors", []):
            key = a["emoji"].replace("\ufe0f", "") if a.get("emoji") else ""
            m3 = (EMOJI3D.get(key) or ANIMAL3D.get(key)) if key and not a.get("keep_emoji") else None
            if a.get("image"): self.people.append((a, None)); continue
            if a.get("animal") or a.get("object"): m3 = a.get("animal") or a.get("object"); a = dict(a, emoji=a.get("emoji", "x"))
            if m3:   # objects are real 3D models, not flat emoji
                p = self._emoji_prop(a, m3); self.props.append((p, model(m3, p, rng))); continue
            self.people.append((a, Person(a) if not a.get("emoji") else None))
        self.title = title
        self.stars = None
        if self.set.get("stars"):
            r2 = np.random.default_rng(seed + 3); n = 700
            self.stars = (r2.uniform(-math.pi, math.pi, n), r2.uniform(-0.05, 1.2, n), r2.uniform(0.4, 1.0, n), r2.integers(1, 3, n))
        self.fx = spec.get("fx", [])
        self._ray = {}; self._pics = {}
        self._font = None

    def _dress(self, spec, rng):
        """Fill the place with scenery (flowers, houses, lamps, furniture…) away from the action."""
        used = [p.get("at", [0, 0, 0]) for p in spec.get("props", [])] + [a.get("at", [0, 0, 0]) for a in spec.get("actors", [])]
        fx, _, fz = (list(spec["look"]) if spec.get("look") else (np.mean(np.array(used, float), 0).tolist() if used else [0, 0, 3]))
        def free(x, z, r=1.6):
            if z < fz - 1.0 and abs(x - fx) < 4.0: return False          # between camera and subject
            if abs(x - fx) < 2.2 and z < fz + 1.8: return False            # the stage itself
            return all((x - u[0]) ** 2 + (z - u[2]) ** 2 > r * r for u in used)
        def put(m, x, z, opt=None, **kw):
            if not free(x, z, kw.pop("r", 1.6)): return
            o = dict(opt or {}); p = {"m": m, "at": [x, 0, z], **kw}; p.update(o)
            self.props.append((p, model(m, p, rng))); used.append([x, 0, z])
        G = self.set.get("ground"); n = self.setname
        self._extras = []
        def extra(x, z, walk=None, pose=None, who=None, face=None, y=0.0, r=0.9):
            if not free(x, z, r) or (walk and not free(walk, z, r)): return
            a = {"who": who or rng.choice(["man", "woman", "kid", "girl", "oldman", "oldwoman", "businessman", "student", "man", "woman"]),
                 "at": [x, y, z], "extra": True, "shirt": "#%02x%02x%02x" % rng.choice([(200, 70, 70), (70, 120, 200), (80, 160, 90), (230, 170, 50), (150, 90, 190), (60, 60, 70), (240, 240, 240)])}
            if walk is not None:
                a["walk"] = {"to": [walk, 0, z], "at": rng.uniform(-0.3, 0.1), "dur": rng.uniform(1.1, 1.8)}
            else:
                a["pose"] = pose or rng.choice(["idle", "wave", "think", "point", "idle"])
                a["face"] = face or rng.choice(["left", "right"])
            self._extras.append(a)
        def crowd(nw, ns, zr, xr, bench_at=None):
            for k in range(nw):
                z = rng.uniform(*zr); x0 = rng.choice([-1, 1]) * xr
                extra(x0, z, walk=-x0 + rng.uniform(-1, 1))
            for k in range(ns):
                x = rng.choice([-1, 1]) * rng.uniform(1.6, xr + 1); z = rng.uniform(*zr)
                extra(x, z); 
                if rng.random() < 0.5: extra(x + 0.7, z + 0.1, face="left")
            if bench_at:
                bx, bz = bench_at
                if free(bx, bz, 1.2):
                    p = {"m": "bench", "at": [bx, 0, bz]}; self.props.append((p, model("bench", p, rng))); used.append([bx, 0, bz])
                    self._extras.append({"who": rng.choice(["oldman", "oldwoman", "woman", "man"]), "at": [bx - 0.35, 0.2, bz - 0.05], "pose": "sit", "extra": True})
                    if rng.random() < 0.6: self._extras.append({"who": rng.choice(["girl", "kid", "woman"]), "at": [bx + 0.4, 0.2, bz - 0.05], "pose": "sit", "extra": True, "face": "left"})
        if spec.get("extras", True) and not self.set.get("room"):
            if G == "street" or n == "station":
                crowd(4, 2, (fz + 5, fz + 12), 3.2, bench_at=(rng.choice([-1, 1]) * 5.0, fz + 4.5))
            elif n in ("field", "night", "wheat"):
                crowd(2, 1, (fz + 5, fz + 11), 6.0)
            elif G == "beach":
                crowd(1, 2, (fz + 5, fz + 9), 6.0)
                x = rng.choice([-1, 1]) * rng.uniform(3, 6)
                if free(x, fz + 4): self._extras.append({"who": rng.choice(["man", "woman", "girl"]), "at": [x, 0.0, fz + 4], "pose": "lie", "extra": True})
            elif G == "snow":
                crowd(2, 1, (fz + 5, fz + 11), 6.0)
        pal = [(230, 80, 110), (250, 200, 50), (150, 90, 220), (255, 255, 255), (250, 130, 50), (90, 150, 240)]
        hc = ["#c0392b", "#e8d4a8", "#7fa7c9", "#d98c5f", "#9bc48a", "#f2c14e", "#b5838d"]
        if self.set.get("room"):
            if n == "room":
                put("shelf", rng.choice([-4.2, 4.2]), 6.6, r=0.5); put("pot", -5.2, 5.5, r=0.5); put("pot", 5.2, 5.5, r=0.5)
                for x in (-2.6, 2.6):
                    p = {"m": "wallframe", "at": [x + fx * 0.0, 1.9, 6.95], "scale": 1.2, "color": rng.choice(["#d4a017", "#8b5a2b"])}
                    self.props.append((p, model("frame", p, rng)))
            elif n == "lab":
                for x in (-4.5, 4.5):
                    p = {"m": "table", "at": [x, 0, 6.0]}; self.props.append((p, model("table", p, rng)))
                    for k in range(3):
                        q = {"m": "flask", "at": [x - 0.6 + k * 0.6, 0.85, 6.0], "scale": 0.8, "color": rng.choice(["#5ad17a", "#4aa3ff", "#ff6b9a"]), "small": True}
                        self.props.append((q, model("flask", q, rng)))
                put("shelf", 0 if abs(fx) > 2 else 3.8, 6.7, r=0.3)
            return
        if G == "grass" and n in ("field", "wheat", "night", "forest", "forest_storm"):
            for k in range(46):
                x, z = rng.uniform(-9, 9), rng.uniform(fz - 2, fz + 14)
                put("flower", x, z, {"color": "#%02x%02x%02x" % rng.choice(pal)}, r=0.5, scale=rng.uniform(1.2, 1.9))
            for k in range(10): put("bush", rng.uniform(-12, 12), rng.uniform(fz + 3, fz + 22), {"seed": k}, scale=rng.uniform(0.8, 1.6))
            if n in ("field", "night"):
                for k in range(5): put("house", rng.choice([-1, 1]) * rng.uniform(5, 14), rng.uniform(fz + 8, fz + 26), {"color": rng.choice(hc)}, yaw=rng.uniform(-30, 30), r=3)
                for k in range(6): put("tree", rng.uniform(-14, 14), rng.uniform(fz + 5, fz + 25), scale=rng.uniform(1.0, 1.6), r=2)
                put("fence", fx + rng.choice([-1, 1]) * 4.5, fz + 3.5, yaw=rng.uniform(-20, 20), r=1)
        elif G == "street" or n == "station":
            if n == "station":
                for k in range(9):
                    x = -14 + k * 3.5 + rng.uniform(-0.6, 0.6)
                    m = "building" if k % 3 else "house"
                    put(m, x, fz + rng.uniform(13, 18), {"color": rng.choice(hc), "lit": False, "h": rng.uniform(4, 9)}, r=1.5)
                for side in (-1, 1):
                    for k in range(3): put("house", side * rng.uniform(7, 10), fz + 4 + k * 4, {"color": rng.choice(hc)}, yaw=90 * side, r=2.5)
            for side in (-1, 1):
                for k in range(5):
                    z = fz + 1 + k * 3.2
                    put("lamp", side * 4.6, z, r=0.6) if k % 2 == 0 else put("tree", side * 5.2, z, scale=0.8, r=1.0)
            for k in range(3 if n != "station" and spec.get("cars", True) else 0): put("car", rng.choice([-1, 1]) * 2.4, fz + 5 + k * 4, {"color": rng.choice(hc)}, yaw=90, r=1.5)
            put("bench", rng.choice([-1, 1]) * 5.0, fz + 2.6, yaw=90, r=0.8); put("hydrant", -4.5, fz + 1.5, r=0.4, scale=1.0)
            if n == "street":
                for side in (-1, 1):
                    for k in range(4): put("house", side * 8.0, fz + 3 + k * 5.5, {"color": rng.choice(hc)}, yaw=90 * side, r=2.5)
            for k in range(14): put("flower", rng.choice([-1, 1]) * rng.uniform(4.4, 5.6), rng.uniform(fz, fz + 10), {"color": "#%02x%02x%02x" % rng.choice(pal)}, r=0.3)
        elif G == "beach":
            for k in range(6): put("palm", rng.uniform(-12, 12), rng.uniform(fz + 2, fz + 14), scale=rng.uniform(0.9, 1.4), r=2)
            for k in range(3): put("umbrella", rng.uniform(-8, 8), rng.uniform(fz + 1, fz + 8), r=1.8)
            for k in range(5): put("rock", rng.uniform(-12, 12), rng.uniform(fz + 3, fz + 16), scale=rng.uniform(0.4, 0.9), r=1)
        elif G == "sand":
            for k in range(8): put("cactus", rng.uniform(-14, 14), rng.uniform(fz + 2, fz + 22), scale=rng.uniform(0.8, 1.5), r=2)
            for k in range(8): put("rock", rng.uniform(-14, 14), rng.uniform(fz + 1, fz + 20), scale=rng.uniform(0.4, 1.2), r=1)
        elif G == "snow":
            for k in range(10): put("pine", rng.uniform(-14, 14), rng.uniform(fz + 3, fz + 24), scale=rng.uniform(1.0, 1.8), r=2)
            for k in range(5): put("house", rng.choice([-1, 1]) * rng.uniform(4.5, 12), rng.uniform(fz + 5, fz + 20), {"color": rng.choice(hc)}, yaw=rng.uniform(-30, 30), r=3)
            for k in range(5): put("rock", rng.uniform(-10, 10), rng.uniform(fz + 2, fz + 14), {"color": "#e6edf5"}, scale=rng.uniform(0.4, 0.8), r=1)
        elif n == "space":
            def add(m, at, **kw):
                p = {"m": m, "at": at, **kw}; self.props.append((p, model(m, p, rng)))
            pc = rng.choice(["#d98c5f", "#7fa7c9", "#c9a0dc", "#e8c170"])
            add("ball", [rng.choice([-1, 1]) * rng.uniform(9, 14), rng.uniform(3, 7), fz + rng.uniform(25, 35)], scale=rng.uniform(5, 8), color=pc, spin=4, glow=True)
            neb = spec.get("nebula") or rng.choice(["#b45cc8", "#d96ba0", "#5c7fd9"])
            for k in range(7 if spec.get("nebula") else 3):
                add("bush", [rng.uniform(-14, 14), rng.uniform(4, 12), fz + rng.uniform(40, 55)], scale=rng.uniform(5, 9), color=neb, seed=k, spin=2, glow=True)
            for k in range(8):
                x, y, z = rng.uniform(-7, 7), rng.uniform(-1, 4), fz + rng.uniform(3, 16)
                if abs(x - fx) < 2 and z < fz + 3: continue
                add("rock", [x, y, z], scale=rng.uniform(0.15, 0.5), color="#a89a8c", glow=True, spin=rng.uniform(-30, 30), float=True)
        elif G == "moon":
            for k in range(12): put("rock", rng.uniform(-14, 14), rng.uniform(fz + 1, fz + 22), {"color": "#8f8f94"}, scale=rng.uniform(0.3, 1.1), r=1)
            put("mountain", rng.choice([-1, 1]) * rng.uniform(10, 18), fz + rng.uniform(30, 45), {"color": "#77777c"}, scale=rng.uniform(1.0, 1.6), r=5)
            put("flag", rng.choice([-1, 1]) * rng.uniform(3, 6), fz + rng.uniform(4, 8), {"color": "#c0392b"}, scale=1.8, r=1)
        elif G == "water" and n in ("sea", "beach"):
            for k in range(2): put("island", rng.choice([-1, 1]) * rng.uniform(14, 25), rng.uniform(fz + 25, fz + 45), scale=rng.uniform(0.8, 1.4), r=6)
            put("boat", rng.choice([-1, 1]) * rng.uniform(6, 10), fz + rng.uniform(8, 14), yaw=rng.uniform(0, 180), r=3)

    def _emoji_prop(self, a, m3):
        size = float(a.get("size", 0.6)) * float(a.get("scale", 1.0))
        animal = m3 in set(ANIMAL3D.values()) | {"emu"}
        sc = size * 0.12 if m3 == "house" else (max(0.3, size * 1.15) if animal else max(0.32, size * 1.6))
        dy = -size * 0.5 if a.get("center") else 0.0
        at = list(a.get("at", [0, 0, 0])); at[1] += dy
        p = {"m": m3, "at": at, "scale": sc, "yaw": float(a.get("yaw", 0)), "small": True,
             "float": a.get("float"), "leave": a.get("leave"), "color": a.get("color"), "glow": a.get("glow")}
        if a.get("move") or a.get("walk"):
            w = dict(a.get("move") or a.get("walk")); to = list(w["to"]); to[1] += dy; w["to"] = to; p["move"] = w
        if animal:
            p["animal"] = True; p["small"] = True
            face = -1 if (a.get("face") == "left" or a.get("flip")) else 1
            if p.get("move"): face = 1 if p["move"]["to"][0] >= at[0] else -1
            p["yaw"] = (180.0 if face < 0 else 0.0) + (-25 if face > 0 else 25)   # three-quarter view toward the camera
            if m3 in ("dove", "bird") and (a.get("float") or at[1] > 0.6): p["flap"] = True
            p["breathe"] = True
        elif a.get("spin"): p["spin"] = 60.0 * (1 if float(a["spin"]) > 0 else -1)
        else: p["wobble"] = True
        if a.get("appear") is not None: p["pop"] = float(a["appear"]) * self.dur
        if a.get("hop"): p["hop"] = True
        return p

    # ---------------------------------------------------- camera
    def focus(self):
        if self.sp.get("look"): return np.array(self.sp["look"], np.float64)
        pts = [a.get("at", [0, 0, 0]) for a in self.sp.get("actors", [])] or [p.get("at", [0, 0, 0]) for p in self.sp.get("props", [])] or [[0, 0, 0]]
        c = np.mean(np.array(pts, np.float64), 0); c[1] = c[1] + (0.9 if self.sp.get("actors") else 1.2)
        return c

    def camera(self, lt, f, W, H):
        k = min(1.0, max(0.0, lt / max(0.5, self.dur))); e = _smooth(k)
        shot = self.sp.get("shot", "push")
        look = self.focus()
        if self.sp.get("follow") is not None:     # follow a walking actor
            a = self.sp["actors"][int(self.sp["follow"])]; look = np.array(self._actor_pos(a, lt)[0], np.float64); look[1] += 0.9
        dist = float(self.sp.get("dist", 5.0)); hgt = float(self.sp.get("height", 2.1)); ang = math.radians(float(self.sp.get("angle", 0)))
        if shot == "orbit": ang += math.radians(-25 + 50 * e)
        elif shot == "pan": ang += math.radians(-18 + 36 * e)
        elif shot == "push": dist *= 1.25 - 0.35 * e
        elif shot == "pull": dist *= 0.85 + 0.45 * e
        elif shot == "crane": hgt += -1.2 + 5 * e; dist *= 1.1 - 0.1 * e
        elif shot == "drop": hgt += 6 * (1 - e) ; dist *= 1.2 - 0.2 * e
        elif shot == "low": hgt = 0.35 + 0.3 * e; dist *= 1.1 - 0.25 * e
        elif shot == "high": hgt += 4 + 1.5 * e; dist *= 1.15 - 0.15 * e
        elif shot == "wide": dist *= 1.6 - 0.15 * e; hgt += 1.5
        elif shot == "dolly": look = look + np.array([-2.5 + 5 * e, 0, 0])
        ang += 0.012 * math.sin(lt * 0.9)       # handheld drift
        pos = np.array([look[0] - math.sin(ang) * dist, look[1] - 0.9 + hgt + 0.03 * math.sin(lt * 1.3), look[2] - math.cos(ang) * dist])
        if self.set.get("ground") == "water": pos[1] = max(pos[1], 0.5)
        if self.set.get("room"): pos = np.clip(pos, [-5.5, 0.4, -6.5], [5.5, 3.5, 6.5])
        return Cam(pos, look, f, W, H)

    # ---------------------------------------------------- sky + ground (ray cast)
    def backdrop(self, cam, w, h, t):
        S = self.set
        if (w, h) not in self._ray:
            ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
            self._ray[(w, h)] = ((xs + 0.5 - w / 2) / cam.f, -(ys + 0.5 - h / 2) / cam.f)
        xn, yn = self._ray[(w, h)]
        r, u, fw = (np.asarray(v, np.float32) for v in (cam.r, cam.u, cam.fw))
        dx = r[0] * xn + u[0] * yn + fw[0]; dy = r[1] * xn + u[1] * yn + fw[1]; dz = r[2] * xn + u[2] * yn + fw[2]
        inv = 1 / np.sqrt(dx * dx + dy * dy + dz * dz); dx *= inv; dy *= inv; dz *= inv
        px, py, pz = (float(v) for v in cam.p)
        tint = np.array(S.get("tint", (1, 1, 1)), np.float32)
        if S.get("room"):
            return self._room(dx, dy, dz, px, py, pz, t, tint)
        # sky
        st, sh = np.array(S["sky"][0], np.float32) / 255, np.array(S["sky"][1], np.float32) / 255
        el = np.clip(dy, -0.2, 1)
        g = np.clip(el / 0.55, 0, 1) ** 0.7
        out = sh * (1 - g[..., None]) + st * g[..., None]
        sun = _norm(S["sun"]).astype(np.float32)
        if not S.get("stars") and not S.get("under"):
            cs = dx * sun[0] + dy * sun[1] + dz * sun[2]
            out += (np.clip(cs, 0, 1) ** 60 * 0.9 + np.clip(cs, 0, 1) ** 6 * 0.18)[..., None] * np.array([1, 0.92, 0.75], np.float32)
        cl = S.get("clouds", 0.45 if not S.get("stars") and not S.get("under") and S.get("ground") else 0)
        if cl:
            az = np.arctan2(dx, dz); N = _noise(256, 9, 18, 5)
            uu = ((az / (2 * math.pi) + 0.5 + t * 0.002) * 256 * 3).astype(np.int64) % 256
            vv = (np.clip(dy, 0.01, 1) ** 0.6 * 255 * 1.6).astype(np.int64) % 256
            c = np.clip((N[vv, uu] - (0.62 - 0.25 * cl)) * 3.2, 0, 1) * np.clip(dy * 8, 0, 1)
            ccol = np.array((235, 238, 245) if cl < 0.8 else (150, 156, 168), np.float32) / 255
            out = out * (1 - c[..., None] * 0.85) + ccol * c[..., None] * 0.85
        # ground
        G = S.get("ground")
        if G:
            down = dy < -1e-4
            tt = np.where(down, -py / np.minimum(dy, -1e-4), 0).astype(np.float32)
            gx = px + tt * dx; gz = pz + tt * dz
            col = np.array(S["gcol"], np.float32) / 255
            if G == "water":
                A = S.get("waves", 1.0)
                nx = (np.sin(gx * 1.3 + t * 1.6) * 0.5 + np.sin(gx * 0.7 - gz * 1.1 + t * 1.1) * 0.6 + np.sin(gz * 2.3 + gx * 0.4 + t * 2.3) * 0.25) * 0.09 * A
                nz = (np.cos(gz * 1.2 + t * 1.3) * 0.5 + np.cos(gz * 0.8 + gx * 0.9 + t * 0.9) * 0.6 + np.sin(gx * 2.1 - t * 1.9) * 0.25) * 0.09 * A
                nrm = np.stack([-nx, np.ones_like(nx), -nz], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
                rd = np.stack([dx, dy, dz], -1); rr = rd - 2 * (rd * nrm).sum(-1, keepdims=True) * nrm
                fres = (0.04 + 0.96 * (1 - np.clip(-(rd * nrm).sum(-1), 0, 1)) ** 5)[..., None]
                ry = np.clip(rr[..., 1], 0, 1)[..., None]
                skyc = sh * (1 - ry) + st * ry
                spec = np.clip((rr * sun).sum(-1), 0, 1) ** 160 * (0 if S.get("stars") and not S.get("moon") else 1.6) * np.clip(fres[..., 0] * 3, 0, 1)
                deep = col * (0.6 + 0.4 * np.clip(nrm[..., 1] * 1.0, 0, 1)[..., None])
                gc = deep * (1 - fres) + skyc * fres + spec[..., None]
                foam = np.clip((np.sin(gx * 1.3 + t * 1.6) + np.sin(gz * 2.3 + gx * 0.4 + t * 2.3) - 1.55) * 2.5, 0, 1) * 0.25 * min(1.5, A)
                gc = gc + foam[..., None]
            else:
                N = _noise(256, {"plaza": 7, "grass": 4, "sand": 5, "snow": 6, "street": 7, "moon": 8, "seabed": 9, "beach": 5}.get(G, 4), 20, 4)
                u_ = (gx * 18).astype(np.int64) % 256; v_ = (gz * 18).astype(np.int64) % 256
                n_ = N[v_, u_]
                var = {"plaza": 0.1, "grass": 0.35, "sand": 0.2, "snow": 0.08, "street": 0.12, "moon": 0.4, "seabed": 0.25, "beach": 0.18}.get(G, 0.2)
                gc = col * (1 - var / 2 + var * n_[..., None])
                if G == "street":
                    lane = (np.abs(gx) < 0.08) & ((gz % 3.0) < 1.6) & (tt < 40)
                    side = np.abs(gx) > 4.2
                    gc = np.where(side[..., None], np.array([0.62, 0.6, 0.58]), gc)
                    gc = np.where(lane[..., None], np.array([0.95, 0.85, 0.3]), gc)
                if G == "beach":
                    wet = np.clip((gz - 7) / 2, 0, 1)[..., None]
                    sea = np.array([0.2, 0.5, 0.75]) * (0.88 + 0.12 * (np.sin(gx * 1.5 + t * 1.5) * np.exp(-tt / 12))[..., None])
                    gc = gc * (1 - wet) + sea * wet
                if G == "moon":
                    N2 = _noise(256, 21, 40, 3); c2 = N2[(gz * 6).astype(np.int64) % 256, (gx * 6).astype(np.int64) % 256]
                    gc = gc * (0.85 + 0.3 * (c2[..., None] > 0.7))
                if G == "seabed":
                    caus = (np.sin(gx * 3 + t * 1.2) * np.sin(gz * 3 - t) > 0.6)[..., None] * 0.12
                    gc = gc + caus
            fogd = float(S.get("fog", 70))
            fog = (1 - np.exp(-tt / fogd))[..., None]
            gc = gc * (1 - fog) + sh * fog
            out = np.where(down[..., None], gc, out)
        if S.get("under"):
            depthfog = np.clip(0.35 + 0.0 * dy, 0, 1)[..., None]
            out = out * (1 - depthfog * 0.3) + np.array([0.05, 0.3, 0.45]) * depthfog * 0.3
        out = out * tint
        img = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGB")
        if self.stars is not None:
            d = ImageDraw.Draw(img); az0 = math.atan2(cam.fw[0], cam.fw[2])
            A, E, B, R = self.stars
            for a, e, b, rr in zip(A, E, B, R):
                P = cam.proj(cam.p + np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)]) * 1000)
                if P and 0 <= P[0] < w and 0 <= P[1] < h:
                    tw = 0.75 + 0.25 * math.sin(t * 3 + a * 50); c = int(255 * b * tw)
                    d.ellipse([P[0] - rr * 0.5, P[1] - rr * 0.5, P[0] + rr * 0.5, P[1] + rr * 0.5], fill=(c, c, min(255, c + 15)))
        return img

    def _room(self, dx, dy, dz, px, py, pz, t, tint):
        S = self.set; Xw, Zb, Zf, Hc = 6.0, 7.0, -8.0, 4.2
        big = np.float32(1e9)
        tf = np.where(dy < -1e-4, -py / np.minimum(dy, -1e-4), big)
        tc = np.where(dy > 1e-4, (Hc - py) / np.maximum(dy, 1e-4), big)
        tb = np.where(dz > 1e-4, (Zb - pz) / np.maximum(dz, 1e-4), big)
        tfr = np.where(dz < -1e-4, (Zf - pz) / np.minimum(dz, -1e-4), big)
        tl = np.where(dx < -1e-4, (-Xw - px) / np.minimum(dx, -1e-4), big)
        tr = np.where(dx > 1e-4, (Xw - px) / np.maximum(dx, 1e-4), big)
        T = np.stack([tf, tc, tb, tfr, tl, tr]); idx = T.argmin(0); tt = T.min(0)
        hx, hy, hz = px + tt * dx, py + tt * dy, pz + tt * dz
        wall = np.array(S["room"][0], np.float32) / 255; wall2 = np.array(S["room"][1], np.float32) / 255
        out = np.empty(dx.shape + (3,), np.float32)
        G = S["ground"]; gcol = np.array(S["gcol"], np.float32) / 255
        if G == "floor":
            plank = ((hx * 1.6).astype(np.int64) % 2).astype(np.float32)
            fl = gcol * (0.88 + 0.12 * plank)[..., None] * (0.92 + 0.08 * np.sin(hz * 9)[..., None])
        elif G == "plain": fl = np.broadcast_to(gcol, dx.shape + (3,))
        elif G == "tiles":
            chk = (((np.floor(hx) + np.floor(hz)) % 2) == 0).astype(np.float32)
            fl = gcol * (0.9 + 0.1 * chk)[..., None]
        else:
            N = _noise(256, 12, 20, 4); fl = gcol * (0.85 + 0.25 * N[(hz * 20).astype(np.int64) % 256, (hx * 20).astype(np.int64) % 256])[..., None]
        out[:] = wall
        out = np.where((idx == 0)[..., None], fl, out)
        out = np.where((idx == 1)[..., None], wall * 1.05, out)
        side = (idx == 4) | (idx == 5)
        out = np.where(side[..., None], wall2, out)
        # skirting + a window on the back wall
        if not S.get("minimal"): out = np.where(((idx >= 2) & (hy < 0.15))[..., None], np.array([0.3, 0.2, 0.15]), out)
        if S.get("minimal"): pass
        elif self.setname == "prison":
            bricks = (((hy * 3).astype(np.int64) + ((hx + hz) * 1.5 + (hy * 3).astype(np.int64) * 0.5).astype(np.int64)) % 2).astype(np.float32)
            out = np.where((idx >= 2)[..., None], out * (0.93 + 0.07 * bricks)[..., None], out)
            win = (idx == 2) & (np.abs(hx - 1.5) < 0.7) & (np.abs(hy - 3.0) < 0.45)
            out = np.where(win[..., None], np.array([0.75, 0.85, 1.0]) * (0.6 + 0.4 * ((np.abs((hx - 1.5) * 4 % 1 - 0.5) > 0.12)))[..., None], out)
        else:
            win = (idx == 2) & (np.abs(hx + 2.0) < 1.1) & (np.abs(hy - 2.3) < 0.8)
            sky = np.array([0.6, 0.8, 1.0]) if self.setname != "lab" else np.array([0.85, 0.92, 1.0])
            frame = win & ((np.abs(hx + 2.0) < 0.05) | (np.abs(hy - 2.3) < 0.04))
            out = np.where(win[..., None], sky, out); out = np.where(frame[..., None], np.array([0.95, 0.95, 0.95]), out)
        # soft light pool from above + falloff
        light = np.exp(-((hx) ** 2 + (hz - 1) ** 2) / 30)[..., None]
        out = out * ((0.94 + 0.1 * light) if S.get("minimal") else (0.68 + 0.42 * light))
        corner = np.minimum(np.minimum(Xw - np.abs(hx), np.abs(hz - Zb)), np.abs(hy))
        lo = 0.9 if S.get("minimal") else 0.8
        out = out * (lo + (1 - lo) * np.clip(corner * (4 if S.get("minimal") else 1.5), 0, 1))[..., None]
        out = out * tint
        return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGB")

    # ---------------------------------------------------- props
    def _prop_faces(self, p, faces, lt, t):
        k = lt / max(0.5, self.dur)
        pos = list(p.get("at", [0, 0, 0])); yaw = float(p.get("yaw", 0)); sc = float(p.get("scale", 1)); roll = pitch = 0.0
        if p.get("move"):
            m = p["move"]; e = _smooth((k - m.get("at", 0)) / max(0.05, m.get("dur", 1)))
            to = m["to"]; pos = [pos[i] + (to[i] - pos[i]) * e for i in range(3)]
            if "yaw" in m: yaw += (m["yaw"] - yaw) * e
        water = self.set.get("ground") == "water"
        if water or p.get("rock"):
            A = float(p.get("rock", 1)) * self.set.get("waves", 1.0)
            roll = 0.035 * A * math.sin(t * 1.2 + pos[0]); pitch = 0.02 * A * math.sin(t * 0.9 + pos[2]); pos[1] += 0.06 * A * math.sin(t * 1.4)
        if p.get("sink"):
            a, b = p["sink"]; e = _smooth((k - a) / max(0.05, b - a))
            pitch += e * float(p.get("sink_tilt", 0.35)); pos[1] -= e * float(p.get("sink_depth", 5.0)); roll += e * 0.15
        if p.get("spin"): yaw += lt * float(p["spin"])
        if p.get("wobble"): yaw += 22 * math.sin(lt * 1.3 + pos[0] * 2)
        if p.get("float"): pos[1] += 0.12 * math.sin(lt * 1.5 + pos[0])
        if p.get("hop"): pos[1] += abs(math.sin(lt * 5 + pos[0])) * 0.25
        if p.get("animal") and p.get("move"):
            m = p["move"]; k0 = (k - m.get("at", 0)) / max(0.05, m.get("dur", 1))
            if 0 < k0 < 1: pos[1] += abs(math.sin(lt * 11 + pos[0])) * 0.08 * sc; roll += 0.05 * math.sin(lt * 11)
        if p.get("breathe"): sc *= 1 + 0.025 * math.sin(lt * 3 + pos[0])
        if p.get("flap"): pos[1] += 0.06 * math.sin(lt * 9 + pos[0])
        if p.get("pop") is not None:
            e = mo.ease_out_back(min(1, max(0, (lt - float(p["pop"])) / 0.5))); sc *= max(0.001, e)
        if p.get("fall"):    # topples over
            a, b = p["fall"]; e = _smooth((k - a) / max(0.05, b - a)) ** 2; pitch -= e * 1.5
        return _xform(faces, pos, yaw, sc, roll, pitch)

    # ---------------------------------------------------- actors
    DECK = {"ship": 1.0, "liner": 1.0, "warship": 0.8, "tug": 0.7, "boat": 0.35, "lifeboat": 0.35, "raft": 0.15, "island": 0.35,
            "bed": 0.72, "table": 0.85, "desk": 0.88, "bench": 0.55, "chair": 0.53, "station": 0.5, "iceberg": 1.2}

    def _prop_pose(self, p, lt, t):
        """(position, extra y from rocking/sinking) of a prop at scene time lt."""
        k = lt / max(0.5, self.dur); pos = list(p.get("at", [0, 0, 0]))
        if p.get("move"):
            m = p["move"]; e = _smooth((k - m.get("at", 0)) / max(0.05, m.get("dur", 1)))
            pos = [pos[i] + (m["to"][i] - pos[i]) * e for i in range(3)]
        if self.set.get("ground") == "water" or p.get("rock"):
            pos[1] += 0.06 * float(p.get("rock", 1)) * self.set.get("waves", 1.0) * math.sin(t * 1.4)
        if p.get("sink"):
            a, b = p["sink"]; pos[1] -= _smooth((k - a) / max(0.05, b - a)) * float(p.get("sink_depth", 5.0))
        return pos

    def _actor_pos(self, a, lt):
        k = lt / max(0.5, self.dur)
        pos = list(a.get("at", [0, 0, 0])); moving = False
        if a.get("on") is not None:          # standing on a prop: offset from it, follows it
            p = self.sp["props"][int(a["on"])]; pp = self._prop_pose(p, lt, self.start + lt)
            base = [pp[0] + pos[0], pp[1] + self.DECK.get(p.get("m"), 0.0) * float(p.get("scale", 1)) + pos[1], pp[2] + pos[2]]
            if a.get("walk"):
                w = a["walk"]; e = min(1, max(0, (k - w.get("at", 0)) / max(0.05, w.get("dur", 1)))); moving = 0 < e < 1
                base = [base[i] + (w["to"][i] - pos[i]) * e for i in range(3)]
            return base, moving
        w = a.get("walk") or a.get("move")
        if w:
            k0 = (k - w.get("at", 0)) / max(0.05, w.get("dur", 1))
            if 0 < k0 < 1: moving = bool(a.get("walk"))
            e = min(1, max(0, k0)) if a.get("walk") else _smooth(k0)
            to = w["to"]; pos = [pos[i] + (to[i] - pos[i]) * e for i in range(3)]
        if a.get("float"): pos[1] += 0.12 * math.sin(lt * 1.5 + pos[0])
        if a.get("hop"): pos[1] += abs(math.sin(lt * 5 + pos[0])) * 0.25
        if self.set.get("ground") == "water" and a.get("swim"): pos[1] = -0.2 + 0.08 * math.sin(lt * 2 + pos[0])
        return pos, moving

    def _actor_sprite(self, a, person, cam, lt, t):
        pos, moving = self._actor_pos(a, lt)
        P = cam.proj(pos)
        if not P: return None
        appear = a.get("appear")
        k_in = 1.0
        if appear is not None:
            k_in = mo.ease_out_back(min(1, max(0, (lt - appear * self.dur) / 0.45)))
            if k_in <= 0.01: return None
        if a.get("leave") is not None and lt > a["leave"] * self.dur: return None
        scale = float(a.get("scale", 1.0)) * k_in
        face = 1 if a.get("face", "right") == "right" else -1
        w = a.get("walk") or a.get("move")
        if w and moving:
            dxw = w["to"][0] - a["at"][0]
            face = 1 if dxw >= 0 else -1
        # the actor's facing is in world x; flip if the camera looks along -z
        if cam.fw[2] < -0.3: face = -face
        if person is not None:
            height = 1.75 * (0.7 if person.o.get("kid") else 1.0) * scale
            s = cam.f * height / P[2] / 6.0
            if s < 1.2: return None
            pose = a.get("pose", "walk" if moving else "idle")
            if a.get("poses"):   # [[k, pose], ...] pose changes over the scene
                for kk, pp in a["poses"]:
                    if lt / max(0.5, self.dur) >= kk: pose = pp
            im = person.render(s, pose, t + hash(str(a.get("at"))) % 5, moving, face)
            # feet at (3s, 6.6s) of the 6s x 7.2s canvas (approx. after rotation: bottom centre)
            if pose in ("lie", "swim", "fall"): ax, ay = im.width / 2, im.height * 0.75
            else: ax, ay = 3 * s, 6.6 * s
            return (P[2], im, P[0] - ax, P[1] - ay, s * 1.2, P)
        if a.get("image"):    # a real picture (transparent PNG) standing in the world, "size" = height
            src = self._pics.setdefault(a["image"], None) or Image.open(os.path.join(BASE, a["image"])).convert("RGBA"); self._pics[a["image"]] = src
            hh = max(4, int(cam.f * float(a.get("size", 1)) * scale / P[2])); im = src.resize((max(2, int(hh * src.width / src.height)), hh), Image.LANCZOS)
            return (P[2] - 2.0, im, P[0] - im.width / 2, P[1] - im.height, im.width * 0.45, P)
        ch = a["emoji"]; size = float(a.get("size", 0.6)) * scale
        px = cam.f * size / P[2]
        if px < 4: return None
        im = emoji(ch, px)
        if a.get("flip") or (face < 0 and a.get("turn", True) and w): im = im.transpose(Image.FLIP_LEFT_RIGHT)
        if moving:   # little squash-and-stretch while walking
            sq = 1 + 0.06 * math.sin(lt * 14); im = im.resize((max(1, int(im.width / sq)), max(1, int(im.height * sq))), Image.BILINEAR)
        if a.get("spin"): im = im.rotate(lt * float(a["spin"]) * 57, expand=True, resample=Image.BICUBIC)
        return (P[2], im, P[0] - im.width / 2, P[1] - im.height * (0.92 if not a.get("center") else 0.5), im.width * 0.35, P)

    # ---------------------------------------------------- frame
    def render(self, t):
        W, H = self.W, self.H; lt = t - self.start
        q = 3 if self.set.get("ground") in ("water", "beach") or self.set.get("room") else 2   # sky/sea are soft: lower res
        hw, hh = W // q, H // q
        cam_h = self.camera(lt, self.f / q, hw, hh)
        img = self.backdrop(cam_h, hw, hh, t)
        if self.set.get("earth") or self.set.get("moon"):
            import globe3d
            if not hasattr(self, "_globe"): self._globe = globe3d.Globe("earth" if self.set.get("earth") else "moon")
            dirv = np.array([-0.45, 0.38, 1.0]); P = cam_h.proj(cam_h.p + dirv * 100)
            if P:
                e = self._globe.render(hh * (0.11 if self.set.get("earth") else 0.07) * q / 2, spin=t * 0.1, t=t, light=(0.8, 0.2, 0.5))
                img.paste(e, (int(P[0] - e.width / 2), int(P[1] - e.height / 2)), e)
        full = img.resize((W, H), Image.BILINEAR).convert("RGBA")
        cam = self.camera(lt, self.f, W, H)
        d = ImageDraw.Draw(full, "RGBA")
        sun = _norm(self.set["sun"]); amb = self.set.get("amb", 0.55); tint = np.array(self.set.get("tint", (1, 1, 1)))
        clip_water = self.set.get("ground") in ("water",)
        items = []
        # props -> faces
        for p, faces in self.props:
            if p.get("leave") is not None and lt > float(p["leave"]) * self.dur: continue
            model_ = p.get("model") or p.get("m"); glow = p.get("glow") or (model_ in SCENT and model_ not in ("mangotree", "logs"))
            contour = {}
            for pts, col in self._prop_faces(p, faces, lt, t):
                if clip_water or True: pts = _clip_y(pts, 0.0 if clip_water else -50)
                if len(pts) < 3: continue
                c = np.mean(pts, 0)
                n = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0])); nn = np.linalg.norm(n)
                if nn < 1e-9: continue
                n = n / nn
                # orient the normal outwards: away from the prop's anchor (convex-ish parts)
                anchor = np.array(p.get("at", [0, 0, 0]), np.float64) + np.array([0, 1.0, 0])
                if np.dot(n, c - cam.p) > 0: n = -n            # face the camera (two-sided, no culling glitches)
                P2 = [cam.proj(q) for q in pts]
                if any(q is None for q in P2): continue
                lam = amb + (1 - amb) * max(0.0, float(np.dot(n, sun))) * 1.15
                if glow: lam = 0.85 + 0.35 * max(0.0, float(np.dot(n, sun)))
                cc = tuple(int(min(255, v * lam * tt)) for v, tt in zip(col, tint))
                items.append((float(np.linalg.norm(c - cam.p)) - (2.0 if p.get("small") else 0.0) - (col[3] * float(p.get("scale", 1)) if len(col) > 3 else 0.0), "poly", ([(q[0], q[1]) for q in P2], cc, 0.88 if p.get("small") else 0.55, len(col) < 4)))
                part = col[4] if len(col) > 4 else (0 if model_ in SILHOUETTE else None)
                if part is not None: contour.setdefault(part, []).append((items[-1][0], [(q[0], q[1]) for q in P2]))
            for grp in contour.values():
                far = max(c_[0] for c_ in grp) + 0.02
                items += [(far, "ink", pp) for _, pp in grp]
        # actors
        for a, person in self.people:
            spr = self._actor_sprite(a, person, cam, lt, t)
            if spr: items.append((spr[0] * 1.0 - 0.05, "spr", spr))
        for dist, kind, data in sorted(items, key=lambda q: -q[0]):
            if kind == "ink":
                d.line(data + data[:1], fill=INK, width=max(5, int(W / (110 if p_small(data) else 220))), joint="curve")
            elif kind == "poly":
                pts, cc, ol, ink = data
                if ink: d.polygon(pts, fill=cc, outline=INK, width=max(2, int(W / 400)))   # cel ink outlines
                else: d.polygon(pts, fill=cc)
            else:
                z, im, x, y, shw, P = data
                if not self.set.get("under") and not self.set.get("ground") is None:
                    sh = Image.new("RGBA", (max(2, int(shw * 2.4)), max(2, int(shw * 0.6))), (0, 0, 0, 0))
                    ImageDraw.Draw(sh).ellipse([0, 0, sh.width - 1, sh.height - 1], fill=(0, 0, 0, 80))
                    gy = cam.proj((cam.p[0] + 0, 0, 0))
                    full.alpha_composite(sh, (int(P[0] - sh.width / 2), int(P[1] - sh.height / 2)))
                if (tint != 1).any():
                    r_, g_, b_, a_ = im.split()
                    im = Image.merge("RGBA", (r_.point(lambda v: int(v * tint[0])), g_.point(lambda v: int(v * tint[1])), b_.point(lambda v: int(v * tint[2])), a_))
                full.alpha_composite(im, (int(x), int(y)))
                d = ImageDraw.Draw(full, "RGBA")
        self._effects(full, cam, lt, t)
        return full

    # ---------------------------------------------------- effects
    def _effects(self, full, cam, lt, t):
        W, H = self.W, self.H; d = ImageDraw.Draw(full, "RGBA"); k = lt / max(0.5, self.dur)
        S = min(W, H)
        for e in self.fx:
            typ = e.get("type")
            if typ == "rain" or self.setname == "storm" and typ is None:
                rng = random.Random(int(t * 30))
                for _ in range(160):
                    x, y = rng.uniform(0, W), rng.uniform(0, H); L = rng.uniform(S * 0.03, S * 0.06)
                    d.line([x, y, x - L * 0.25, y + L], fill=(200, 210, 230, 110), width=2)
            elif typ == "snow":
                rng = random.Random(5)
                for i in range(140):
                    x0, sp, r = rng.uniform(0, W), rng.uniform(0.05, 0.12), rng.uniform(2, 6)
                    y = (rng.uniform(0, H) + t * sp * H) % H; x = x0 + math.sin(t + i) * S * 0.02
                    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 200))
            elif typ == "mist":   # perfume spray: "pos" nozzle, "dir" +1/-1, puffs at "at" (number or list)
                P = cam.proj(e.get("pos", [0, 1, 0]))
                if not P: continue
                for a0 in (e["at"] if isinstance(e.get("at"), list) else [e.get("at", 0.3)]):
                    dt = lt - a0 * self.dur
                    if not 0 <= dt < 1.8: continue
                    rng = random.Random(int(a0 * 997)); q = dt / 1.8; u = cam.f / P[2] * float(e.get("size", 1.0)); col = _hex(e.get("color"), (255, 226, 130))
                    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
                    for i in range(70):
                        sp, an = rng.uniform(0.3, 1.5), rng.uniform(-0.38, 0.38); go = mo.ease_out_cubic(min(1, dt / 0.9)) * sp
                        x = P[0] + float(e.get("dir", 1)) * math.cos(an) * go * u; y = P[1] - math.sin(an) * go * u - 0.25 * q * u * rng.random()
                        r = u * rng.uniform(0.015, 0.09) * (0.5 + 1.6 * q); c = _mix(col, (255, 255, 255), rng.random() * 0.7)
                        ld.ellipse([x - r, y - r, x + r, y + r], fill=c + (int(190 * (1 - q)),))
                    full.alpha_composite(lay); d = ImageDraw.Draw(full, "RGBA")
            elif typ == "bubbles":
                rng = random.Random(9)
                for i in range(40):
                    x0, sp, r = rng.uniform(0, W), rng.uniform(0.05, 0.15), rng.uniform(4, 16)
                    y = H - ((rng.uniform(0, H) + t * sp * H) % H); x = x0 + math.sin(t * 2 + i) * S * 0.015
                    d.ellipse([x - r, y - r, x + r, y + r], outline=(220, 240, 255, 180), width=2)
            elif typ == "lightning":
                at = e.get("at", 0.3)
                for a0 in ([at] if not isinstance(at, list) else at):
                    dt = k - a0
                    if 0 <= dt * self.dur < 0.25:
                        full.alpha_composite(Image.new("RGBA", (W, H), (230, 235, 255, int(160 * (1 - dt * self.dur / 0.25)))))
                        rng = random.Random(int(a0 * 100)); x = W * rng.uniform(0.2, 0.8); y = 0
                        pts = [(x, y)]
                        while y < H * 0.45: x += rng.uniform(-S * 0.05, S * 0.05); y += rng.uniform(S * 0.03, S * 0.07); pts.append((x, y))
                        d.line(pts, fill=(255, 255, 240, 255), width=max(3, S // 160))
            elif typ in ("explosion", "splash", "smoke", "burst"):
                at = float(e.get("at", 0.4)); dt = lt - at * self.dur
                pos = e.get("pos", [0, 0.5, 0]); P = cam.proj(pos)
                if not P: continue
                if typ == "smoke":   # a continuous plume, from "at" on
                    if lt < float(e.get("at", 0)) * self.dur: continue
                    fade = min(1, (lt - float(e.get("at", 0)) * self.dur) / 0.8)
                    for i in range(14):
                        ph = (t * 0.3 + i / 14) % 1; R = cam.f * float(e.get("size", 1.0)) * (0.18 + ph * 0.55) / P[2]
                        x = P[0] + cam.f * (ph * 2.2) / P[2] * float(e.get("drift", -1)) + math.sin(i * 3.1 + t) * R * 0.3
                        y = P[1] - cam.f * ph * 3.2 / P[2]
                        d.ellipse([x - R, y - R, x + R, y + R], fill=(85, 85, 92, int(70 * (1 - ph) * fade)))
                    continue
                if dt < 0 or dt > 1.6: continue
                q = dt / 1.6; R = cam.f * float(e.get("size", 2.0)) / P[2] * (0.3 + 1.2 * mo.ease_out_cubic(min(1, dt / 0.6)))
                if typ == "splash":
                    for i in range(14):
                        a = math.pi * (0.1 + 0.8 * i / 13); h = R * (1.2 - q) * (0.6 + 0.4 * math.sin(i * 7))
                        x = P[0] + math.cos(a) * R * 0.7 * (0.3 + q); y = P[1] - math.sin(a) * h
                        r = S * 0.012 * (1 - q * 0.6); d.ellipse([x - r, y - r, x + r, y + r], fill=(235, 245, 255, int(230 * (1 - q))))
                    continue
                if dt < 0.12 and typ == "explosion": full.alpha_composite(Image.new("RGBA", (W, H), (255, 240, 200, int(170 * (1 - dt / 0.12)))))
                for i, (c, rs) in enumerate((((255, 120, 40), 1.0), ((255, 200, 80), 0.7), ((255, 250, 200), 0.38))):
                    rr = R * rs * (1 - 0.2 * q); al = int(255 * (1 - q) ** 1.5)
                    blob_ = [(P[0] + math.cos(a) * rr * (0.85 + 0.15 * math.sin(a * 5 + i + t * 8)), P[1] - rr * 0.4 + math.sin(a) * rr * (0.85 + 0.15 * math.cos(a * 7 + i))) for a in np.linspace(0, 2 * math.pi, 24)]
                    d.polygon(blob_, fill=c + (al,))
                for i in range(8):
                    ph = q; R2 = R * (0.4 + ph * 0.8)
                    x = P[0] + math.cos(i * 0.8) * R * 0.9 * ph; y = P[1] - R * 0.8 - ph * R * 1.2 + math.sin(i) * R * 0.2
                    d.ellipse([x - R2 * 0.5, y - R2 * 0.5, x + R2 * 0.5, y + R2 * 0.5], fill=(60, 55, 55, int(150 * (1 - ph))))

    def events(self):
        """Camera shake + sound cues for the renderer."""
        ev = []
        for e in self.fx:
            typ = e.get("type"); at = e.get("at", 0.4)
            for a0 in (at if isinstance(at, list) else [at]):
                tt = self.start + self.dur * float(a0)
                if typ == "explosion": ev.append({"t": tt, "shake": 16, "sound": "boom"})
                elif typ == "lightning": ev.append({"t": tt, "shake": 6, "sound": "boom"})
                elif typ == "shake": ev.append({"t": tt, "shake": float(e.get("amount", 12)), "sound": e.get("sound")})
                elif typ == "splash": ev.append({"t": tt, "shake": 5})
                elif typ == "mist": ev.append({"t": tt, "sound": "whoosh"})
                elif typ == "burst": ev.append({"t": tt, "sound": "sparkle"})
        return ev

def _clip_y(pts, y0):
    """Clip a polygon to y >= y0 (the water line)."""
    out = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        ia, ib = a[1] >= y0, b[1] >= y0
        if ia: out.append(a)
        if ia != ib:
            t = (y0 - a[1]) / (b[1] - a[1]); out.append(tuple(a[j] + (b[j] - a[j]) * t for j in range(3)))
    return out

# ================================================================== overlays (label chip, big pop text)
_tile_cache = {}
def _icon_tile(ch, size):
    key = (ch, size)
    if key in _tile_cache: return _tile_cache[key]
    if len(_tile_cache) > 200: _tile_cache.clear()
    im = Image.new("RGBA", (int(size * 1.3), int(size * 1.3)), (0, 0, 0, 0)); o = size * 0.1; r = size * 0.24
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([o + size * 0.04, o + size * 0.1, o + size * 1.04, o + size * 1.1], r, fill=(30, 20, 40, 110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(1, size * 0.05))))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([o, o, o + size, o + size], r, fill=(255, 250, 242), outline=INK, width=max(2, int(size * 0.045)))
    e = emoji(ch, size * 0.62)
    im.alpha_composite(e, (int(o + size / 2 - e.width / 2), int(o + size / 2 - e.height / 2)))
    _tile_cache[key] = im; return im

class Overlay:
    def __init__(self, spec, W, H, start, dur, font):
        self.sp, self.W, self.H, self.start, self.dur, self.font = spec, W, H, start, dur, font
        self.cache = {}

    def _f(self, size):
        if size not in self.cache:
            self.cache[size] = ImageFont.truetype(self.font, size) if self.font else ImageFont.load_default()
        return self.cache[size]

    def draw(self, frame, t):
        W, H = self.W, self.H; lt = t - self.start; S = min(W, H); d = ImageDraw.Draw(frame, "RGBA")
        lab = self.sp.get("label")
        if lab:
            k = mo.ease_out_back(min(1, max(0, (lt - 0.15) / 0.45)))
            if k > 0.01:
                f = self._f(int(S * 0.048)); txt = lab.upper(); w = d.textlength(txt, font=f); pad = S * 0.022
                x = W / 2 - w / 2; y = H * 0.085 - (1 - k) * H * 0.04
                d.rounded_rectangle([x - pad * 1.6, y - pad, x + w + pad * 1.6, y + f.size + pad * 1.2], pad, fill=(255, 196, 0, int(240 * min(1, k))))
                d.text((x, y - f.size * 0.04), txt, font=f, fill=(20, 20, 24, int(255 * min(1, k))))
        icons = self.sp.get("icons")
        if icons:   # row of white tiles popping in one by one (overshoot), gentle bob
            t0 = float(self.sp.get("icons_at", 0.2)) * self.dur; step = float(self.sp.get("icons_step", 0.3))
            n = len(icons); size = S * (0.16 if n <= 3 else 0.13); gap = size * 1.3
            for k, ch in enumerate(icons):
                kk = (lt - t0 - k * step) / 0.25
                if kk <= 0: continue
                sc = mo.ease_out_back(min(1.0, kk)); sz = size * sc
                if sz < 6: continue
                tl = _icon_tile(ch, int(sz))
                x = W / 2 + (k - (n - 1) / 2) * gap - tl.width / 2
                y = H * float(self.sp.get("icons_y", 0.17)) - tl.height / 2 + math.sin(lt * 3 + k) * S * 0.006
                frame.alpha_composite(tl, (int(x), int(y)))
            d = ImageDraw.Draw(frame, "RGBA")
        big = self.sp.get("big")
        if big:
            at = float(big.get("at", 0.25)) * self.dur
            k = mo.ease_out_back(min(1, max(0, (lt - at) / 0.5)))
            if k > 0.01:
                size = int(S * 0.2 * (big.get("scale", 1.0))); f = self._f(max(8, int(size * k)))
                txt = str(big["text"]); w = d.textlength(txt, font=f)
                y = H * float(big.get("y", 0.2))
                for o in range(int(S * 0.012), 0, -2):
                    d.text((W / 2 - w / 2 + o * 0.5, y + o), txt, font=f, fill=(0, 0, 0, 90))
                d.text((W / 2 - w / 2, y), txt, font=f, fill=(255, 212, 0), stroke_width=max(2, int(size * k * 0.06)), stroke_fill=(25, 20, 30))
                if big.get("sub"):
                    f2 = self._f(int(S * 0.05)); w2 = d.textlength(big["sub"], font=f2)
                    d.text((W / 2 - w2 / 2, y + size * k * 1.08), big["sub"], font=f2, fill=(255, 255, 255, int(255 * min(1, k))), stroke_width=max(2, int(S * 0.006)), stroke_fill=(25, 20, 30))
