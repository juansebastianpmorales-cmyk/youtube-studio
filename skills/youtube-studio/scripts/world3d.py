"""2D characters in a 3D world (look "studio", scene key "world").

A small software 3D renderer (numpy + PIL, no GPU): a perspective camera that slowly orbits the
host, a ray-cast floor and back wall (or a lunar plain to the horizon), lit boxes (desk, crates,
a lander), shaded 3D spheres (globe3d), ground decals (footprints) and flat 2D cut-out
characters (the studio host) standing in the scene as billboards, with ground shadows.
The world is drawn at half resolution (soft, like depth of field); the host is drawn sharp.

  "world": {"preset": "studio"}                        the orange studio as a real 3D room
  "world": {"preset": "moon", "footprints": true}      lunar plain, black sky, Earth up high;
                                                       the host wears a space helmet
  optional: "orbit": 6 (degrees of camera orbit over the scene), "props": false
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import motion as mo

def _tile_studio_wall(n=256):
    im = Image.new("RGB", (n, n), (34, 30, 52)); d = ImageDraw.Draw(im)
    g = int(n * 0.06); r = int(n * 0.08)
    d.rounded_rectangle([g, g, n - g, n - g], r, fill=(222, 110, 62))
    d.rounded_rectangle([g + n * 0.07, g + n * 0.07, n - g - n * 0.07, n - g - n * 0.07], r, fill=(208, 100, 56))
    d.line([g + r, g + 3, n - g - r, g + 3], fill=(255, 185, 140), width=4)
    return np.asarray(im, np.float32) / 255

def _tile_planks(n=256):
    rng = np.random.default_rng(3); a = np.zeros((n, n, 3), np.float32)
    for i in range(4):
        tone = rng.uniform(0.85, 1.1)
        a[:, i * n // 4:(i + 1) * n // 4] = np.array([0.55, 0.33, 0.2]) * tone
    grain = np.asarray(Image.fromarray((rng.random((8, 64)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 255
    a *= (0.88 + 0.2 * grain.T[..., None])
    a[:, ::n // 4] *= 0.55
    return np.clip(a, 0, 1)

def _tile_moon(n=512):
    import globe3d
    rng = np.random.default_rng(5)
    base = globe3d.fnoise(n, n, 61, 6, 4)
    img = np.ones((n, n, 3), np.float32) * np.array([0.55, 0.55, 0.57]) * (0.75 + 0.45 * base[..., None])
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    for _ in range(60):
        cx, cy, r = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(4, 40) * rng.random() ** 1.5 + 3
        dx = (xx - cx + n / 2) % n - n / 2; dy = (yy - cy + n / 2) % n - n / 2
        d = np.sqrt(dx * dx + dy * dy) / r
        img *= np.where(d < 0.85, 0.8, 1.0)[..., None]
        img *= (1 + 0.25 * np.exp(-((d - 1) / 0.15) ** 2))[..., None]
    return np.clip(img, 0, 1)

_tiles = {}
def tile(name):
    if name not in _tiles: _tiles[name] = {"wall": _tile_studio_wall, "planks": _tile_planks, "moon": _tile_moon}[name]()
    return _tiles[name]

class Cam:
    def __init__(self, pos, yaw, f, W, H):
        self.p = np.array(pos, np.float32); self.yaw = yaw; self.f, self.W, self.H = f, W, H
        self.c, self.s = math.cos(yaw), math.sin(yaw)

    def to_cam(self, P):
        dx, dy, dz = float(P[0] - self.p[0]), float(P[1] - self.p[1]), float(P[2] - self.p[2])
        return self.c * dx - self.s * dz, dy, self.s * dx + self.c * dz

    def proj(self, P):
        x, y, z = self.to_cam(P)
        if z < 0.05: return None
        return float(self.W / 2 + self.f * x / z), float(self.H / 2 - self.f * y / z), float(z)

class World:
    def __init__(self, spec, W, H, layout, env, start, dur, fps=30):
        import studio
        self.spec, self.W, self.H, self.start, self.dur = spec, W, H, start, dur
        self.preset = spec.get("preset", "studio")
        tall = H > W; self.f = H * (0.88 if tall else 1.0)
        pos, pose = (layout[0], layout[1]) if layout else ("center", "talk")
        # put the host where the 2D layout wants him, then solve the camera from that
        if pos == "center": s = min(W, H) * (0.16 if tall else 0.12); sx, sy = W * 0.5, H * (0.55 if tall else 0.4)
        else: s = min(W, H) * 0.115; sx, sy = (W * (0.8 if tall else 0.88) if pos != "left" else W * 0.2), H * (0.83 if tall else 0.68)
        self.R = self.f * 0.25 / s                     # camera distance to the host (host is 1.6 tall)
        self.camY = (sy - H / 2) / (self.f / self.R) + 1.2375
        self.psi0 = math.atan((W / 2 - sx) / self.f)
        self.orbit = math.radians(spec.get("orbit", 11))
        self.host = studio.Host(W, H, pos, pose, start + (0.25 if layout else 0), env, enter=True) if layout else None
        if self.host and layout and len(layout) > 2 and layout[2]: self.host.saber_col = layout[2]
        self.helmet = self.preset == "moon"
        rng = random.Random(7)
        if self.preset == "moon":
            self.rocks = [(rng.uniform(-9, 9), rng.uniform(2, 30), rng.uniform(0.15, 0.6)) for _ in range(22)]
            self.rocks = [r for r in self.rocks if abs(r[0]) > 1.2 or r[1] > 4]
            self.prints = [(-0.55 - i * 0.07 + 0.14 * (1 if i % 2 else -1), 0.3 + i * 0.42) for i in range(45)] if spec.get("footprints", True) else []
            sky = Image.new("RGB", (int(W * 1.6), H), (2, 3, 8)); d = ImageDraw.Draw(sky)
            for _ in range(int(W * H / 5000)):
                x, y = rng.uniform(0, sky.width), rng.uniform(0, H * 0.6); r_ = rng.choice([1, 1, 1, 2, 2, 3]); c = rng.randint(150, 255)
                d.ellipse([x - r_, y - r_, x + r_, y + r_], fill=(c, c, min(255, c + 20)))
            self.sky = sky
        self.boxes = []
        if self.preset == "studio" and spec.get("props", True):
            self.boxes = [((-3.6, 0, 4.2), (2.6, 0.85, 1.0), (150, 92, 55)),        # desk
                          ((-3.55, 0.85, 4.05), (2.7, 0.07, 1.15), (186, 120, 72)),   # desk top
                          ((2.4, 0, 3.0), (0.7, 0.7, 0.7), (196, 150, 90)),           # crates
                          ((2.55, 0.7, 3.1), (0.55, 0.55, 0.55), (210, 165, 100)),
                          ((3.3, 0, 2.2), (0.6, 0.6, 0.6), (188, 140, 85))]
        if self.preset == "moon":
            self.boxes = [((-4.2, 0.5, 9.0), (1.6, 1.0, 1.6), (205, 170, 70)),        # lander body (gold foil)
                          ((-4.05, 1.5, 9.15), (1.3, 0.55, 1.3), (190, 190, 200))]
        self._fl = {}

    # -------------------------------------------------- camera for scene time lt
    def camera(self, lt, f):
        k = mo.ease_out_cubic(min(1, max(0, lt / max(0.5, self.dur))))
        a = self.orbit * (k - 0.5) + 0.004 * math.sin(lt * 2.1)     # slow orbit + tiny handheld drift
        pos = (self.R * math.sin(a), self.camY + 0.015 * math.sin(lt * 1.3), -self.R * math.cos(a))
        return Cam(pos, -a + self.psi0, f, None, None)

    # -------------------------------------------------- planes (ray cast, half res)
    def planes(self, cam, w, h):
        key = (w, h)
        if key not in self._fl:
            ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
            self._fl[key] = ((xs + 0.5 - w / 2) / cam.f, -(ys + 0.5 - h / 2) / cam.f)
        dxc, dyc = self._fl[key]
        dx = cam.c * dxc + cam.s * 1.0; dz = -cam.s * dxc + cam.c * 1.0; dy = dyc   # camera -> world
        out = np.zeros((h, w, 3), np.float32)
        px, py, pz = (float(v) for v in cam.p)
        tf = np.where(dy < -1e-4, -py / np.minimum(dy, -1e-4), np.inf)
        if self.preset == "studio":
            Zw = 7.0; tw = np.where(dz > 1e-4, (Zw - pz) / np.maximum(dz, 1e-4), np.inf)
            floor = tf < tw
            T = tile("planks"); n = T.shape[0]
            tf_ = np.where(np.isfinite(tf), tf, 0); fx = px + tf_ * dx; fz = pz + tf_ * dz
            u = ((fx * n / 1.6).astype(np.int64)) % n; v = ((fz * n / 1.6).astype(np.int64)) % n
            fcol = T[np.where(floor, v, 0), np.where(floor, u, 0)]
            fshade = np.clip(1.05 - tf / 18, 0.35, 1)[..., None]
            spot = np.exp(-((fx) ** 2 + (fz - 0.4) ** 2) / 3.5)[..., None] * 0.35     # warm pool of light under the host
            fcol = fcol * fshade + spot * np.array([0.5, 0.3, 0.15])
            T2 = tile("wall"); n2 = T2.shape[0]
            tw_ = np.where(np.isfinite(tw), tw, 0); wx = px + tw_ * dx; wy = py + tw_ * dy
            u2 = ((wx * n2 / 1.25).astype(np.int64)) % n2; v2 = ((-wy * n2 / 1.25).astype(np.int64)) % n2
            wcol = T2[np.where(~floor, v2, 0), np.where(~floor, u2, 0)]
            glow = np.exp(-((wx + 2.5) ** 2 + (wy - 3.2) ** 2) / 9)[..., None] * 0.35
            wcol = wcol * (0.78 + 0.25 * np.clip(wy / 4, 0, 1))[..., None] + glow * np.array([1.0, 0.65, 0.35])
            wcol = np.where((wy < 0.06)[..., None], np.array([0.2, 0.12, 0.09]), wcol)   # skirting
            out = np.where(floor[..., None], fcol, wcol)
            return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGB"), None
        # moon: ground to the horizon, black starry sky
        ground = np.isfinite(tf)
        T = tile("moon"); n = T.shape[0]
        gx = px + np.where(ground, tf, 0) * dx; gz = pz + np.where(ground, tf, 0) * dz
        u = ((gx * n / 7).astype(np.int64)) % n; v = ((gz * n / 7).astype(np.int64)) % n
        g = T[v, u] * (0.95 - 0.1 * np.clip(gx / 10, -1, 1))[..., None]
        fog = (1 - np.exp(-np.where(ground, tf, 0) / 40))[..., None]
        g = g * (1 - fog) + np.array([0.02, 0.02, 0.04]) * fog
        mask = Image.fromarray((ground * 255).astype(np.uint8), "L")
        return Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8), "RGB"), mask

    # -------------------------------------------------- objects
    def draw_box(self, d, cam, origin, size, color, light=(-0.55, 0.75, -0.4)):
        x0, y0, z0 = origin; sx, sy, sz = size
        V = [(x0 + i * sx, y0 + j * sy, z0 + k * sz) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
        faces = [((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)), ((0, 4, 5, 1), (0, -1, 0)), ((2, 3, 7, 6), (0, 1, 0)),
                 ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))]
        L = np.array(light); L = L / np.linalg.norm(L)
        items = []
        for idx, nrm in faces:
            c = np.mean([V[i] for i in idx], 0)
            if np.dot(np.array(nrm), c - cam.p) >= 0: continue          # facing away
            P = [cam.proj(V[i]) for i in idx]
            if any(p is None for p in P): continue
            sh = 0.45 + 0.6 * max(0, float(np.dot(nrm, -L)))
            items.append((np.mean([p[2] for p in P]), [(p[0], p[1]) for p in P], tuple(int(min(255, v * sh)) for v in color)))
        for _, poly, col in sorted(items, key=lambda q: -q[0]):
            d.polygon(poly, fill=col, outline=tuple(int(v * 0.6) for v in col))

    def render(self, t):
        """Full-size RGBA frame of the world (host included) at absolute time t."""
        W, H = self.W, self.H; lt = t - self.start
        hw, hh = W // 2, H // 2
        cam = self.camera(lt, self.f / 2); cam.W, cam.H = hw, hh
        img, gmask = self.planes(cam, hw, hh)
        if self.preset == "moon":
            off = int((cam.yaw * cam.f) % (self.sky.width - hw)) if self.sky.width > hw else 0
            sky = self.sky.resize((int(self.sky.width / 2), hh)) if self.sky.height != hh else self.sky
            sk = sky.crop((off % max(1, sky.width - hw), 0, off % max(1, sky.width - hw) + hw, hh))
            img = Image.composite(img, sk, gmask)
            # the Earth hanging in the black sky, infinitely far: only rotation moves it
            import globe3d
            if not hasattr(self, "earth"): self.earth = globe3d.Globe("earth")
            dirv = (-0.55, 0.42, 1.0); x, y, z = cam.to_cam((cam.p[0] + dirv[0], cam.p[1] + dirv[1], cam.p[2] + dirv[2]))
            if z > 0:
                ex, ey = hw / 2 + cam.f * x / z, hh / 2 - cam.f * y / z
                e = self.earth.render(hh * 0.12, spin=t * 0.2, t=t, light=(0.8, 0.2, 0.5))
                img.paste(e, (int(ex - e.width / 2), int(ey - e.height / 2)), e)
        d = ImageDraw.Draw(img, "RGBA")
        objs = []
        for o, s_, c in self.boxes:
            P = cam.proj((o[0] + s_[0] / 2, o[1] + s_[1] / 2, o[2] + s_[2] / 2))
            if P: objs.append((P[2], "box", (o, s_, c)))
        if self.preset == "moon":
            for (x, z, r) in self.rocks: objs.append((cam.to_cam((x, 0, z))[2], "rock", (x, z, r)))
        if self.preset == "studio" and self.spec.get("props", True):
            objs.append((cam.to_cam((-2.6, 1.3, 4.6))[2], "globe", ("earth", (-2.6, 1.15, 4.6), 0.3)))
            objs.append((cam.to_cam((1.6, 2.6, 5.8))[2], "globe", ("saturn", (1.6, 2.5 + 0.08 * math.sin(t * 1.4), 5.8), 0.55)))
        for depth, kind, data in sorted(objs, key=lambda q: -q[0]):
            if depth <= 0.1: continue
            if kind == "box":
                o, s_, c_ = data
                if self.preset == "moon" and o[1] > 0.4 and s_[1] >= 1.0:      # lander legs and footpads
                    for lx, lz in ((o[0], o[2]), (o[0] + s_[0], o[2]), (o[0], o[2] + s_[2]), (o[0] + s_[0], o[2] + s_[2])):
                        top = cam.proj((lx, o[1] + 0.2, lz)); ft = cam.proj((lx + (lx - o[0] - s_[0] / 2) * 0.5, 0.02, lz + (lz - o[2] - s_[2] / 2) * 0.5))
                        if top and ft:
                            d.line([top[0], top[1], ft[0], ft[1]], fill=(170, 170, 180), width=max(2, int(cam.f * 0.06 / ft[2])))
                            r_ = cam.f * 0.15 / ft[2]; d.ellipse([ft[0] - r_, ft[1] - r_ * 0.35, ft[0] + r_, ft[1] + r_ * 0.35], fill=(150, 150, 160))
                self.draw_box(d, cam, *data)
            elif kind == "rock":
                x, z, r = data; c = cam.proj((x, r * 0.35, z)); g0 = cam.proj((x, 0, z))
                if not c or not g0: continue
                rr = cam.f * r / c[2]
                if rr < 1: continue
                ri = _rock(int(rr * 2) + 2)
                top = int(c[1] - ri.height / 2); cut = int(g0[1]) - top + int(rr * 0.15)
                if cut > 0: img.paste(ri.crop((0, 0, ri.width, min(ri.height, cut))), (int(c[0] - ri.width / 2), top), ri.crop((0, 0, ri.width, min(ri.height, cut))))
                d = ImageDraw.Draw(img, "RGBA")
            elif kind == "globe":
                import globe3d
                name, P, r = data; c = cam.proj(P)
                if not c: continue
                if not hasattr(self, "_g"): self._g = {}
                if name not in self._g: self._g[name] = globe3d.Globe(name)
                gi = self._g[name].render(cam.f * 2 * r / c[2], spin=t * 0.5, t=t, light=(-0.7, 0.45, 0.55))
                img.paste(gi, (int(c[0] - gi.width / 2), int(c[1] - gi.height / 2)), gi)
                d = ImageDraw.Draw(img, "RGBA")
        for (x, z) in getattr(self, "prints", []):                     # footprints decals on the ground
            pts = [cam.proj((x + dx_, 0.001, z + dz_)) for dx_, dz_ in ((-0.075, -0.16), (0.075, -0.16), (0.08, 0.16), (-0.08, 0.16))]
            if any(p is None for p in pts): continue
            d.polygon([(p[0], p[1]) for p in pts], fill=(48, 48, 54, 230))
        # host: a flat 2D cut-out standing in the 3D scene, with a soft ground shadow
        full = img.resize((W, H), Image.BILINEAR).convert("RGBA")
        if self.host is not None:
            camF = self.camera(lt, self.f); camF.W, camF.H = W, H
            P = camF.proj((0, 0, 0))
            if P:
                s = camF.f * 0.25 / P[2]; self.host.s = s
                sh = Image.new("RGBA", (int(s * 3.2), int(s * 0.9)), (0, 0, 0, 0))
                ImageDraw.Draw(sh).ellipse([0, 0, sh.width - 1, sh.height - 1], fill=(0, 0, 0, 110))
                sh = sh.filter(ImageFilter.GaussianBlur(s * 0.12))
                full.alpha_composite(sh, (int(P[0] - sh.width / 2), int(P[1] - sh.height / 2)))
                self.host.cx, self.host.cy = P[0], P[1] - 4.95 * s
                self.host.draw(full, t)
                if self.helmet and t >= self.host.start:
                    hx, hy, r = self.host.cx, self.host.cy + math.sin(t * 2.4) * s * 0.03, s * 1.45
                    hl = Image.new("RGBA", (int(r * 2.4), int(r * 2.4)), (0, 0, 0, 0)); hd = ImageDraw.Draw(hl); c = r * 1.2
                    hd.ellipse([c - r, c - r, c + r, c + r], fill=(180, 220, 255, 45), outline=(235, 245, 255, 230), width=max(3, int(s * 0.08)))
                    hd.arc([c - r * 0.75, c - r * 0.8, c + r * 0.2, c + r * 0.3], 200, 250, fill=(255, 255, 255, 200), width=max(3, int(s * 0.1)))
                    full.alpha_composite(hl, (int(hx - c), int(hy - c - s * 0.15)))
        return full

_rocks = {}
def _rock(n):
    n = max(4, min(400, n)); n -= n % 2
    if n not in _rocks:
        import globe3d
        if len(_rocks) > 80: _rocks.clear()
        g = globe3d.Globe("asteroid"); im = g.render(n, spin=n * 0.37, t=0, light=(0.8, 0.5, 0.4))
        _rocks[n] = im.convert("RGB").convert("RGBA") if False else im
    return _rocks[n]
