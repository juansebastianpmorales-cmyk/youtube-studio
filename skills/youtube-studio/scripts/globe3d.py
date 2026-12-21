"""Shaded 3D planets for the 'motion' look, rendered with numpy (no GPU, no Blender).

Each body is a real sphere: an equirectangular texture (made procedurally, so no image
rights involved) is wrapped on it, it spins around a tilted axis, and it is lit by a
light direction, with a soft day/night line, ocean glint, city lights on the night side,
drifting clouds, an atmosphere rim and a halo. Saturn gets rings that pass in front of and
behind the planet; an asteroid gets a lumpy tumbling outline.

  g = Globe("earth"); img = g.render(size_px, spin_radians, t=seconds)   # RGBA, centred on the planet

Kinds: earth, moon, sun, mars, venus, mercury, jupiter, saturn, uranus, neptune, asteroid.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TW, TH = 1024, 512
MAX_INTERNAL = 520          # spheres are shaded at most this big, then smoothly upscaled

NAMES = {"tierra": "earth", "luna": "moon", "sol": "sun", "marte": "mars", "mercurio": "mercury",
         "júpiter": "jupiter", "jupiter": "jupiter", "saturno": "saturn", "urano": "uranus",
         "neptuno": "neptune", "asteroide": "asteroid", "meteorito": "asteroid"}
EMOJI = {"🌍": "earth", "🌎": "earth", "🌏": "earth", "🌕": "moon", "🌙": "moon", "☀️": "sun",
         "🪐": "saturn", "☄️": "asteroid"}

def kind_of(name):
    n = str(name).strip().lower()
    return EMOJI.get(name, NAMES.get(n, n))

# ------------------------------------------------------------------ textures
def fnoise(h, w, seed, octaves=5, base=4, persist=0.55):
    """Fractal value noise, seamless left-right, 0..1."""
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        gw = base * 2 ** o; gh = max(2, gw // 2)
        g = rng.random((gh + 1, gw)).astype(np.float32)
        gp = np.concatenate([g[:, -2:], g, g[:, :3]], 1)
        W2 = int(round(w * (gw + 5) / gw)); off = int(round(2 * w / gw))
        a = np.asarray(Image.fromarray(gp, "F").resize((W2, h), Image.BICUBIC))[:, off:off + w]
        out += a * amp; tot += amp; amp *= persist
    out /= tot; lo, hi = np.percentile(out, 1), np.percentile(out, 99)
    return np.clip((out - lo) / (hi - lo + 1e-6), 0, 1)

def _lat():
    return np.repeat(((0.5 - (np.arange(TH) + 0.5) / TH) * 180)[:, None], TW, 1).astype(np.float32)

def _mix(a, b, k):
    k = np.asarray(k, np.float32)[..., None] if np.ndim(k) else k
    return a * (1 - k) + np.asarray(b, np.float32) * k

def _craters(img, seed, n, rmin, rmax, depth=0.25):
    rng = np.random.default_rng(seed); lat = _lat()
    lon = np.repeat(((np.arange(TW) + 0.5) / TW * 360 - 180)[None, :], TH, 0)
    for _ in range(n):
        la, lo, r = rng.uniform(-70, 70), rng.uniform(-180, 180), rng.uniform(rmin, rmax) * rng.random() ** 1.5 + rmin
        y0 = int((0.5 - la / 180) * TH); ry = int(r / 180 * TH * 1.3) + 2
        ys = slice(max(0, y0 - ry), min(TH, y0 + ry))
        dl = (lon[ys] - lo + 180) % 360 - 180
        d = np.sqrt((dl * np.cos(np.radians(la))) ** 2 + (lat[ys] - la) ** 2) / r
        floor = np.clip(1 - d, 0, 1) > 0.12
        rim = np.exp(-((d - 1.0) / 0.12) ** 2)
        f = np.where(floor, 1 - depth, 1.0) + rim * depth * 0.9
        img[ys] *= f[..., None]
    return img

def _bands(seed, colors, turb=0.06, freq=9, spot=None):
    lat = _lat() / 90; n = fnoise(TH, TW, seed, 5, 6)
    v = (lat + (n - 0.5) * turb) * freq
    idx = (np.floor(v) % len(colors)).astype(int); frac = v - np.floor(v)
    c = np.asarray(colors, np.float32) / 255
    f = (frac * frac * (3 - 2 * frac))[..., None]
    img = c[idx] * (1 - f) + c[(idx + 1) % len(colors)] * f
    if spot:
        la, lo, rx, ry, col = spot
        lon = np.repeat(((np.arange(TW) + 0.5) / TW * 360 - 180)[None, :], TH, 0)
        d = ((lon - lo) / rx) ** 2 + ((_lat() - la) / ry) ** 2
        img = _mix(img, np.asarray(col, np.float32) / 255, np.clip(1.6 - d, 0, 1))
    return img * (0.9 + 0.2 * fnoise(TH, TW, seed + 9, 4, 16)[..., None])

_tex = {}
def texture(kind):
    if kind in _tex: return _tex[kind]
    lat = _lat(); alat = np.abs(lat); T = {"spec": None, "clouds": None, "lights": None}
    if kind == "earth":
        n = fnoise(TH, TW, 7, 6, 3); m = fnoise(TH, TW, 8, 5, 5); land = n > 0.55
        deep, shallow = np.array([0.03, 0.12, 0.36]), np.array([0.10, 0.38, 0.70])
        ocean = _mix(np.broadcast_to(deep, (TH, TW, 3)), shallow, np.clip((n - 0.30) / 0.25, 0, 1) ** 2)
        green, brown, sand = np.array([0.16, 0.42, 0.16]), np.array([0.45, 0.38, 0.22]), np.array([0.80, 0.68, 0.45])
        ground = _mix(np.broadcast_to(green, (TH, TW, 3)), brown, np.clip((m - 0.3) * 1.6, 0, 1) * 0.8)
        ground = _mix(ground, sand, np.clip((m - 0.5) * 3, 0, 1) * np.clip((40 - alat) / 14, 0, 1) * np.clip((alat - 6) / 10, 0, 1))
        ground *= (0.85 + 0.3 * (n - 0.55))[..., None]
        img = np.where(land[..., None], ground, ocean)
        ice = np.clip((alat - 71 + (m - 0.5) * 12) / 4, 0, 1)
        img = _mix(img, [0.95, 0.97, 1.0], ice)
        T["spec"] = (~land).astype(np.float32) * (1 - ice)
        c = fnoise(TH, TW, 9, 6, 6); c2 = fnoise(TH, TW, 10, 4, 3)
        T["clouds"] = np.clip((c * 0.7 + c2 * 0.5 - 0.62) * 3.2, 0, 0.92)
        s = fnoise(TH, TW, 11, 2, 160, 0.8) * fnoise(TH, TW, 12, 3, 20)
        T["lights"] = (land & (alat < 60)).astype(np.float32) * np.clip((s - 0.45) * 5, 0, 1) * (n > 0.58)
    elif kind in ("moon", "mercury", "asteroid"):
        n = fnoise(TH, TW, 21 + len(kind), 6, 4); base = {"moon": (0.62, 0.62, 0.64), "mercury": (0.58, 0.54, 0.50),
                                                         "asteroid": (0.46, 0.40, 0.35)}[kind]
        img = np.ones((TH, TW, 3), np.float32) * np.array(base) * (0.8 + 0.4 * n[..., None])
        if kind == "moon": img *= (1 - 0.38 * np.clip((fnoise(TH, TW, 23, 5, 3) - 0.55) * 6, 0, 1))[..., None]
        img = _craters(img, 30 + len(kind), 220 if kind != "asteroid" else 110, 0.8, 9 if kind != "asteroid" else 18, 0.16)
    elif kind == "sun":
        a = fnoise(TH, TW, 41, 6, 24, 0.6); b = fnoise(TH, TW, 42, 5, 8)
        img = np.stack([a, b], -1)                         # mixed per frame, see _sun_color
    elif kind == "mars":
        n = fnoise(TH, TW, 51, 6, 4); m = fnoise(TH, TW, 52, 5, 3)
        img = _mix(np.broadcast_to(np.array([0.76, 0.36, 0.18]), (TH, TW, 3)), [0.42, 0.20, 0.12], np.clip((m - 0.5) * 3, 0, 1))
        img *= (0.85 + 0.3 * n)[..., None]; img = _mix(img, [0.95, 0.93, 0.9], np.clip((alat - 72 + (n - 0.5) * 10) / 4, 0, 1))
    elif kind == "venus":
        n = fnoise(TH, TW, 61, 6, 4); v = np.sin(lat / 8 + n * 6)
        img = _mix(np.broadcast_to(np.array([0.90, 0.78, 0.52]), (TH, TW, 3)), [0.98, 0.92, 0.72], (v + 1) / 2)
    elif kind == "jupiter":
        img = _bands(71, [(222, 205, 180), (190, 140, 100), (235, 225, 205), (170, 120, 85), (215, 185, 150), (150, 110, 80)],
                     0.08, 11, (-22, 40, 14, 7, (200, 90, 60)))
    elif kind == "saturn":
        img = _bands(81, [(232, 214, 170), (214, 190, 140), (240, 226, 190), (200, 170, 120)], 0.03, 8)
    elif kind == "uranus":
        img = _bands(91, [(150, 215, 225), (140, 205, 220), (160, 222, 230)], 0.02, 5)
    elif kind == "neptune":
        img = _bands(95, [(60, 100, 220), (50, 85, 200), (80, 120, 235), (45, 75, 190)], 0.05, 7, (-20, 0, 12, 6, (30, 50, 140)))
    else:
        raise ValueError("unknown globe kind: %s" % kind)
    T["img"] = np.clip(img, 0, 1).astype(np.float32); _tex[kind] = T
    return T

ATMO = {"earth": (110, 170, 255), "venus": (255, 225, 160), "neptune": (110, 150, 255), "uranus": (170, 235, 245),
        "mars": (255, 170, 130), "jupiter": (240, 215, 180), "saturn": (245, 225, 180)}

# ------------------------------------------------------------------ geometry
_grids = {}
def _grid(S, pad):
    key = (S, pad)
    if key not in _grids:
        if len(_grids) > 40: _grids.clear()
        N = int(S * pad); xs = ((np.arange(N) + 0.5) / N * 2 - 1) * pad
        X, Y = np.meshgrid(xs, xs); _grids[key] = (X.astype(np.float32), -Y.astype(np.float32))
    return _grids[key]

def _rot(spin, tilt):
    cs, ss, ct, st = math.cos(spin), math.sin(spin), math.cos(tilt), math.sin(tilt)
    Ry = np.array([[cs, 0, ss], [0, 1, 0], [-ss, 0, cs]]); Rx = np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]])
    return Rx @ Ry      # body -> view

def _norm(v): v = np.asarray(v, np.float32); return v / np.linalg.norm(v)

class Globe:
    def __init__(self, kind, tilt=None):
        self.kind = kind_of(kind); self.T = texture(self.kind)
        self.tilt = {"earth": 0.41, "uranus": 0.5, "saturn": 0.47, "asteroid": 0.6}.get(self.kind, 0.15) if tilt is None else tilt
        self._halo = {}

    def pad(self):
        return {"sun": 1.9, "saturn": 2.45}.get(self.kind, 1.28 if self.kind in ATMO else 1.04)

    def render(self, size, spin=0.0, t=0.0, light=(-0.75, 0.35, 0.6), haze=0.0, night_lights=True, ring_tilt=0.42):
        """RGBA image centred on the body; the body's diameter is `size` px."""
        size = max(4, int(size)); S = min(size, MAX_INTERNAL if self.kind != "saturn" else 300); pad = self.pad()
        X, Y = _grid(S, pad); N = X.shape[0]
        out = np.zeros((N, N, 4), np.float32)
        R = X * X + Y * Y
        if self.kind == "asteroid":       # lumpy outline that changes as it tumbles
            phi = np.arctan2(Y, X)
            lump = 0.5 * np.sin(2 * phi + spin * 0.7) + 0.3 * np.sin(3 * phi - spin * 1.1 + 1) + 0.2 * np.sin(5 * phi + spin * 0.5 + 2)
            k = 1 - 0.16 * (0.5 + 0.5 * lump); X, Y = X / k, Y / k; R = X * X + Y * Y
        r = np.sqrt(R); inside = r < 1 + 2.0 / S
        x, y = X[inside], Y[inside]; z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
        M = _rot(spin, self.tilt)
        bx = M[0, 0] * x + M[1, 0] * y + M[2, 0] * z; by = M[0, 1] * x + M[1, 1] * y + M[2, 1] * z
        bz = M[0, 2] * x + M[1, 2] * y + M[2, 2] * z
        lon = np.arctan2(bx, bz); lat = np.arcsin(np.clip(by, -1, 1))
        u = ((lon / (2 * math.pi) + 0.5) * TW).astype(np.int32) % TW
        v = np.clip(((0.5 - lat / math.pi) * TH).astype(np.int32), 0, TH - 1)
        a = np.clip((1 - r[inside]) * S * 0.5 + 0.5, 0, 1)
        if self.kind == "sun":
            col = self._sun_color(u, v, t, z)
        else:
            L = _norm(light); ndl = x * L[0] + y * L[1] + z * L[2]
            day = np.clip((ndl + 0.08) / 0.4, 0, 1); diff = np.clip(ndl, 0, 1)
            base = self.T["img"][v, u]
            if self.T["clouds"] is not None:
                uc = (u + int(t * 6)) % TW; cl = self.T["clouds"][v, uc][:, None]
                base = base * (1 - cl) + cl * 0.97
            col = base * (0.05 + 1.1 * diff * day)[:, None]
            if self.T["spec"] is not None:
                Hh = _norm(L + np.array([0, 0, 1])); ndh = np.clip(x * Hh[0] + y * Hh[1] + z * Hh[2], 0, 1)
                sp = (ndh ** 60) * self.T["spec"][v, u] * day * 0.8
                if self.T["clouds"] is not None: sp = sp * (1 - cl[:, 0])
                col = col + sp[:, None] * np.array([1.0, 0.95, 0.85])
            if night_lights and self.T["lights"] is not None:
                li = self.T["lights"][v, u] * (1 - day) * (1 - (cl[:, 0] if self.T["clouds"] is not None else 0))
                col = col + li[:, None] * np.array([1.0, 0.75, 0.35]) * 0.9
            if haze > 0:
                col = col * (1 - haze) + np.array([0.33, 0.26, 0.22]) * (0.15 + 0.6 * diff)[:, None] * haze
            if self.kind in ATMO:
                rim = (1 - z) ** 2.5 * (0.25 + 0.9 * np.clip(ndl + 0.3, 0, 1))
                col = col + rim[:, None] * np.array(ATMO[self.kind]) / 255 * 0.9
        rgba = np.concatenate([np.clip(col, 0, 1), a[:, None]], 1)
        out[inside] = rgba
        if self.kind == "saturn": out = self._rings(out, X, Y, light, ring_tilt)
        img = Image.fromarray((out * 255).astype(np.uint8), "RGBA")
        if S != size: img = img.resize((int(N * size / S),) * 2, Image.BICUBIC)
        halo = self.halo(size, img.width)
        if halo is not None:
            halo = halo.copy(); hx = (halo.width - img.width) // 2
            halo.alpha_composite(img, (hx, hx)); img = halo
        return img

    def _sun_color(self, u, v, t, z):
        A = self.T["img"]; a = A[v, (u + int(t * 9)) % TW, 0]; b = A[v, (u - int(t * 5)) % TW, 1]
        g = np.clip(a * 0.65 + b * 0.5 - 0.05 + 0.06 * math.sin(t * 2.3), 0, 1)
        hot, cool = np.array([1.0, 0.93, 0.62]), np.array([1.0, 0.48, 0.08])
        col = cool * (1 - g[:, None]) + hot * g[:, None]
        limb = (0.45 + 0.55 * np.sqrt(z))[:, None]
        return col * limb + (1 - z)[:, None] ** 3 * np.array([0.6, 0.25, 0.0])

    def _rings(self, out, X, Y, light, rt):
        nx, ny, nz = 0.0, math.cos(rt), math.sin(rt)
        zz = -(Y * ny) / max(nz, 1e-3); rho = np.sqrt(X * X + Y * Y + zz * zz)
        band = (rho > 1.25) & (rho < 2.25)
        q = (rho - 1.25) / 1.0
        dens = (0.72 + 0.18 * np.sin(q * 41) + 0.1 * np.sin(q * 97)) * np.where(np.abs(q - 0.62) < 0.04, 0.12, 1.0) * (1 - 0.35 * q)
        dens = dens * band * np.clip(np.minimum(q, 1 - q) * 20, 0, 1)
        col = np.stack([0.84 + 0.06 * np.sin(q * 20), 0.76 + 0.05 * np.sin(q * 20), 0.60 + 0.04 * np.sin(q * 33)], -1)
        ring = np.concatenate([col * 0.95, (dens * 0.9)[..., None]], -1)
        front = zz >= 0                     # lower half of the ellipse is nearer than the planet
        # composite: ring behind planet first (where planet absent), then ring in front over planet
        a_r = ring[..., 3:4]; a_p = out[..., 3:4]
        back_mask = (~front)[..., None]
        res = out.copy()
        # back ring under the planet
        under = np.where(back_mask, a_r, 0)
        res_rgb = out[..., :3] * a_p + ring[..., :3] * under * (1 - a_p)
        res_a = a_p + under * (1 - a_p)
        # front ring over everything
        over = np.where(back_mask, 0, a_r)
        res_rgb = ring[..., :3] * over + res_rgb * (1 - over); res_a = over + res_a * (1 - over)
        res[..., :3] = np.where(res_a > 0, res_rgb / np.maximum(res_a, 1e-4), 0); res[..., 3:4] = res_a
        return res

    def halo(self, size, N):
        if self.kind not in ATMO and self.kind != "sun": return None
        key = (int(size), N)
        if key not in self._halo:
            if len(self._halo) > 80: self._halo.clear()
            g = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(g); c = N / 2; r = size / 2
            if self.kind == "sun":
                for k, al in ((1.75, 40), (1.45, 70), (1.2, 120), (1.05, 200)):
                    d.ellipse([c - r * k, c - r * k, c + r * k, c + r * k], fill=(255, 170, 60, al))
                g = g.filter(ImageFilter.GaussianBlur(r * 0.22))
            elif self.kind == "saturn":
                d.ellipse([c - r * 1.08, c - r * 1.08, c + r * 1.08, c + r * 1.08], fill=ATMO[self.kind] + (60,))
                g = g.filter(ImageFilter.GaussianBlur(r * 0.08))
            else:
                d.ellipse([c - r * 1.1, c - r * 1.1, c + r * 1.1, c + r * 1.1], fill=ATMO[self.kind] + (110,))
                g = g.filter(ImageFilter.GaussianBlur(r * 0.08))
            self._halo[key] = g
        return self._halo[key]

# ------------------------------------------------------------------ title hero
class GlobeHero:
    """A spinning 3D planet as the hero of a title scene, with the Hero's rays and glow."""
    def __init__(self, kind, cx, cy, size, glow, start):
        import motion as mo
        self.base = mo.Hero(None, cx, cy, size, glow, start)
        self.g = Globe(kind); self.cx, self.cy, self.start, self.size = cx, cy, start, size * 1.25

    def draw(self, frame, t):
        import motion as mo
        k = (t - self.start) / 0.6
        if k < 0: return
        self.base.draw(frame, t)
        s = max(0.05, min(1.08, mo.ease_out_back(min(1, k), 1.8)))
        im = self.g.render(self.size * s, spin=t * 0.45, t=t)
        bob = math.sin(t * 2) * self.size * 0.02
        frame.alpha_composite(im, (int(self.cx - im.width / 2), int(self.cy - im.height / 2 + bob)))
