"""Animated illustrations for the 'motion' look: a scene key "anim" draws a little cartoon
inside a rounded panel, animated over the scene.

  "anim": {"type": "blackout"}                 people at home, the lights (and the Sun) go out
  "anim": {"type": "orbit"}                    the Sun vanishes, the Earth flies off in a straight line
  "anim": {"type": "light_travel", "seconds": 500}   a ray of light crossing from the Sun to the Earth
  "anim": {"type": "moon_dark"}                the Sun's light stops reaching the Moon and it fades out
  "anim": {"type": "freeze", "from": 15, "to": -73}         ocean cross-section freezing on top, fish below
  "anim": {"type": "vents"}                    deep-sea hydrothermal vent with smoke, worms and crabs
  "anim": {"type": "spin", "slow": "Venus", "fast": "Tierra"}  two planets spinning, one very slowly
  "anim": {"type": "sunrise_west"}             the Sun rising on the WEST side of the horizon
  "anim": {"type": "greenhouse"}               sunlight comes in, heat bounces back under a thick atmosphere
  "anim": {"type": "journey", "vehicle": "✈️", "count": "19 años", "from": "Tierra", "target": "sun"|"moon", "to": "Luna"}
Common keys: "at": 0.0-1.0 = when the key event happens (fraction of the scene).
"""
import math, random
from PIL import Image, ImageDraw, ImageFilter

import motion as mo

def lerp(a, b, k): return a + (b - a) * k
def clamp(k): return max(0.0, min(1.0, k))
def mix(c1, c2, k): return tuple(int(lerp(a, b, clamp(k))) for a, b in zip(c1, c2))

_emoji = {}
def emoji(ch, size):
    size = max(6, int(size)); key = (ch, size)
    if key not in _emoji: _emoji[key] = mo.emoji_img(ch, size)
    return _emoji[key]

def paste_c(img, im, x, y):
    if im is None: return
    pos = (int(x - im.width / 2), int(y - im.height / 2))
    if img.mode == "RGB": img.paste(im, pos, im)
    else: img.alpha_composite(im, pos)

def overlay(img, color, a):
    img.paste(color, (0, 0, img.width, img.height), Image.new("L", img.size, int(a)))

def glow_disc(r, color, blur=0.5, alpha=200):
    s = int(r * 4); g = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r], fill=color + (alpha,))
    return g.filter(ImageFilter.GaussianBlur(r * blur))

def starry(w, h, top=(6, 8, 22), bot=(18, 22, 48), seed=1, n=None):
    im = Image.new("RGB", (w, h)); grad = Image.linear_gradient("L").resize((w, h))
    im = Image.composite(Image.new("RGB", (w, h), bot), Image.new("RGB", (w, h), top), grad)
    d = ImageDraw.Draw(im, "RGBA"); r = random.Random(seed)
    for _ in range(n or w * h // 2500):
        x, y, b = r.randrange(w), r.randrange(h), r.randint(110, 255); s = r.choice([1, 1, 2, 2, 3])
        d.ellipse([x - s / 2, y - s / 2, x + s / 2, y + s / 2], fill=(b, b, min(255, b + 20)))
    return im

def earth(d, x, y, r):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(48, 126, 230), outline=(15, 30, 60), width=max(2, int(r / 12)))
    for ox, oy, rr in ((-0.35, -0.2, 0.38), (0.3, 0.25, 0.32), (0.15, -0.45, 0.2)):
        d.ellipse([x + ox * r - rr * r, y + oy * r - rr * r * 0.7, x + ox * r + rr * r, y + oy * r + rr * r * 0.7], fill=(70, 180, 90))

def sun(img, x, y, r, k=1.0):
    if k <= 0: return
    paste_c(img, mo._alpha(glow_disc(r * 1.5, (255, 170, 40), 0.6, 170), k), x, y)
    d = ImageDraw.Draw(img, "RGBA"); rr = r * k
    d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 196, 40), outline=(220, 120, 20), width=max(2, int(r / 14)))

def person(d, cx, cy, s, hoodie, hair=(35, 30, 30), skin=(255, 214, 170), dark=0.0, mouth="smile"):
    """Cartoon person sitting: big round head, hoodie. cy = neck position, s = head radius."""
    # body
    d.rounded_rectangle([cx - s * 0.95, cy - s * 0.05, cx + s * 0.95, cy + s * 1.9], radius=s * 0.6, fill=hoodie, outline=(20, 20, 30), width=max(2, int(s / 12)))
    d.line([cx - s * 0.2, cy + s * 0.15, cx - s * 0.22, cy + s * 0.8], fill=(245, 245, 245), width=max(2, int(s / 14)))
    d.line([cx + s * 0.2, cy + s * 0.15, cx + s * 0.22, cy + s * 0.8], fill=(245, 245, 245), width=max(2, int(s / 14)))
    # head
    hy = cy - s * 0.85
    d.ellipse([cx - s, hy - s, cx + s, hy + s], fill=skin, outline=(20, 20, 30), width=max(2, int(s / 12)))
    d.chord([cx - s * 1.02, hy - s * 1.05, cx + s * 1.02, hy + s * 0.55], 180, 360, fill=hair)
    ey = hy + s * 0.1
    for ex in (cx - s * 0.35, cx + s * 0.35):
        d.ellipse([ex - s * 0.09, ey - s * 0.14, ex + s * 0.09, ey + s * 0.14], fill=(25, 25, 30))
    if mouth == "smile": d.arc([cx - s * 0.3, ey + s * 0.05, cx + s * 0.3, ey + s * 0.45], 20, 160, fill=(40, 25, 25), width=max(2, int(s / 12)))
    else: d.ellipse([cx - s * 0.12, ey + s * 0.28, cx + s * 0.12, ey + s * 0.5], fill=(60, 30, 30))
    return hy

class Illustration:
    def __init__(self, spec, W, H, start, dur):
        self.kind = spec.get("type", "blackout"); self.p = spec; self.start, self.dur = start, dur
        if H > W: self.box = (int(W * 0.04), int(H * 0.17), int(W * 0.92), int(H * 0.47))
        else: self.box = (int(W * 0.17), int(H * 0.11), int(W * 0.66), int(H * 0.67))
        x, y, w, h = self.box; self.w, self.h = w, h; self.u = h / 100
        r = int(min(W, H) * 0.035); self.r = r
        self.mask = Image.new("L", (w, h), 0); ImageDraw.Draw(self.mask).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255)
        self.border = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(self.border).rounded_rectangle([0, 0, w - 1, h - 1], r, outline=(255, 255, 255, 235), width=max(4, int(min(W, H) / 200)))
        pad = int(r * 1.4); sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad, pad + r * 0.4, pad + w, pad + h + r * 0.4], r, fill=(0, 0, 0, 160))
        self.shadow, self.pad = sh.filter(ImageFilter.GaussianBlur(r * 0.7)), pad
        self.rng = random.Random(4)
        getattr(self, "setup_" + self.kind, lambda: None)()

    def at(self, default=0.4): return self.p.get("at", default) * self.dur

    # ------------------------------------------------------------ frame
    def draw(self, frame, t):
        lt = t - self.start
        if lt < 0: return
        k = clamp(lt / 0.5); e = mo.ease_out_back(k)
        img = getattr(self, "draw_" + self.kind)(lt).convert("RGBA")
        img.alpha_composite(self.border); img.putalpha(Image.composite(img.getchannel("A"), Image.new("L", img.size, 0), self.mask))
        x, y, w, h = self.box; dy = (1 - e) * frame.height * 0.06 + math.sin(lt * 1.8) * frame.height * 0.003
        if k < 1: img = mo._alpha(img, min(1, k * 2.5))
        frame.alpha_composite(mo._alpha(self.shadow, k), (x - self.pad, int(y - self.pad + dy)))
        frame.alpha_composite(img, (x, int(y + dy)))

    # ------------------------------------------------------------ blackout
    def setup_blackout(self):
        w, h, u = self.w, self.h, self.u; im = Image.new("RGB", (w, h), (240, 205, 160)); d = ImageDraw.Draw(im, "RGBA")
        for i in range(0, w, int(u * 9)): d.line([i, 0, i, h * 0.72], fill=(232, 196, 150), width=int(u * 1.5))  # wallpaper
        d.rectangle([0, h * 0.72, w, h], fill=(150, 98, 64)); d.line([0, h * 0.72, w, h * 0.72], fill=(110, 70, 45), width=int(u))
        self.win = (w * 0.08, h * 0.12, w * 0.36, h * 0.5)
        d.rectangle([w * 0.05, h * 0.73, w * 0.95, h * 0.95], fill=(170, 60, 60))  # rug
        # clock
        cx, cy, cr = w * 0.62, h * 0.2, u * 7
        d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(250, 250, 250), outline=(60, 40, 30), width=int(u))
        d.line([cx, cy, cx, cy - cr * 0.7], fill=(40, 40, 40), width=int(u * 0.8)); d.line([cx, cy, cx + cr * 0.5, cy], fill=(40, 40, 40), width=int(u * 0.8))
        # couch
        d.rounded_rectangle([w * 0.3, h * 0.5, w * 0.92, h * 0.86], radius=u * 5, fill=(70, 110, 160), outline=(30, 45, 70), width=int(u * 0.8))
        self.base = im
        # lamp (drawn per frame for the glow)
        self.lamp = (w * 0.93, h * 0.3)
        fg = Image.new("RGBA", (w, h), (0, 0, 0, 0)); fd = ImageDraw.Draw(fg)
        hy1 = person(fd, w * 0.48, h * 0.58, u * 9, (40, 70, 200))
        hy2 = person(fd, w * 0.72, h * 0.62, u * 7.5, (230, 90, 60), hair=(120, 70, 30))
        fd.rounded_rectangle([w * 0.3, h * 0.72, w * 0.92, h * 0.88], radius=u * 4, fill=(80, 122, 175), outline=(30, 45, 70), width=int(u * 0.8))
        self.fg, self.heads = fg, [(w * 0.48, hy1, u * 9), (w * 0.72, hy2, u * 7.5)]

    def draw_blackout(self, lt):
        w, h, u = self.w, self.h, self.u; T = self.at(0.45); img = self.base.copy(); d = ImageDraw.Draw(img, "RGBA")
        flick = [0, 0.12, 0.2, 0.3, 0.38, 0.55]   # on/off toggles after T
        on = True
        if lt >= T:
            n = sum(1 for f in flick if lt >= T + f); on = n % 2 == 0 and n < len(flick)
            if lt >= T + flick[-1]: on = False
        x0, y0, x1, y1 = self.win
        sky = (120, 190, 255) if on else (5, 6, 15)
        d.rectangle([x0, y0, x1, y1], fill=sky)
        if on: sun(img, x0 + (x1 - x0) * 0.65, y0 + (y1 - y0) * 0.35, u * 5)
        else:
            r = random.Random(2)
            for _ in range(12):
                sx, sy = r.uniform(x0, x1), r.uniform(y0, y1); d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(200, 200, 230))
        d.rectangle([x0, y0, x1, y1], outline=(250, 250, 250), width=int(u * 1.5))
        d.line([(x0 + x1) / 2, y0, (x0 + x1) / 2, y1], fill=(250, 250, 250), width=int(u)); d.line([x0, (y0 + y1) / 2, x1, (y0 + y1) / 2], fill=(250, 250, 250), width=int(u))
        lx, ly = self.lamp
        d.line([lx, ly, lx, h * 0.72], fill=(60, 50, 40), width=int(u * 1.2))
        d.polygon([(lx - u * 6, ly), (lx + u * 6, ly), (lx + u * 4, ly - u * 8), (lx - u * 4, ly - u * 8)], fill=(255, 230, 150) if on else (90, 80, 60))
        if on: paste_c(img, glow_disc(u * 12, (255, 220, 130), 0.8, 120), lx, ly)
        img.paste(self.fg, (0, 0), self.fg)
        if not on:
            overlay(img, (6, 8, 20), 232); d = ImageDraw.Draw(img, "RGBA")
            for hx, hy, s in self.heads:  # only the eyes are visible, blinking
                blink = 0.15 if int((lt - T) * 1.3) % 4 == 3 and (lt * 10) % 10 < 2 else 1
                for ex in (hx - s * 0.35, hx + s * 0.35):
                    d.ellipse([ex - s * 0.2, hy + s * 0.1 - s * 0.26 * blink, ex + s * 0.2, hy + s * 0.1 + s * 0.26 * blink], fill=(250, 250, 250))
                    d.ellipse([ex - s * 0.08, hy + s * 0.1 - s * 0.1 * blink, ex + s * 0.08, hy + s * 0.1 + s * 0.1 * blink], fill=(10, 10, 10))
            q = clamp((lt - T - flick[-1] - 0.2) / 0.3)
            if q > 0:
                for i, (hx, hy, s) in enumerate(self.heads):
                    paste_c(img, mo._alpha(emoji("❓" if i else "😱", s * 1.1 * mo.ease_out_back(q)), q), hx + s * 0.9, hy - s * 1.5)
        elif lt >= T:  # flicker frames: dim
            overlay(img, (6, 8, 20), 120)
        return img

    # ------------------------------------------------------------ orbit
    def setup_orbit(self):
        self.bg = starry(self.w, self.h, seed=3)

    def draw_orbit(self, lt):
        w, h, u = self.w, self.h, self.u; T = self.at(0.35); img = self.bg.copy(); d = ImageDraw.Draw(img, "RGBA")
        cx, cy, R = w * 0.42, h * 0.5, min(w * 0.3, h * 0.36); om = 0.9
        for i in range(0, 360, 6):  # dashed orbit
            a = math.radians(i); d.ellipse([cx + R * math.cos(a) - 2, cy + R * math.sin(a) - 2, cx + R * math.cos(a) + 2, cy + R * math.sin(a) + 2], fill=(110, 120, 160))
        a0 = 2.2
        if lt < T:
            a = a0 + om * lt; ex, ey = cx + R * math.cos(a), cy + R * math.sin(a)
            sun(img, cx, cy, u * 11)
        else:
            a = a0 + om * T; px, py = cx + R * math.cos(a), cy + R * math.sin(a)
            vx, vy = -math.sin(a) * om * R, math.cos(a) * om * R; s = lt - T
            ex, ey = px + vx * s * 1.3, py + vy * s * 1.3
            for j in range(1, 14):  # trail
                tx, ty = px + vx * (s * 1.3) * (j / 14), py + vy * (s * 1.3) * (j / 14)
                d.ellipse([tx - 3, ty - 3, tx + 3, ty + 3], fill=(120, 190, 255))
            f = clamp(1 - s / 0.35); sun(img, cx, cy, u * 11, f)
            if s < 0.6:  # flash ring
                rr = u * 11 + s * u * 60; al = int(200 * (1 - s / 0.6))
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 230, 160, al), width=int(u))
            if s > 0.4:
                d.text((cx, cy), "?", font=mo.ff(None, u * 14), fill=(255, 255, 255), anchor="mm")
        earth(d, ex, ey, u * 5)
        return img

    # ------------------------------------------------------------ light_travel
    def setup_light_travel(self):
        self.bg = starry(self.w, self.h, seed=5)

    def draw_light_travel(self, lt):
        w, h, u = self.w, self.h, self.u; img = self.bg.copy(); d = ImageDraw.Draw(img, "RGBA")
        sx, ex, y = w * 0.08, w * 0.86, h * 0.5
        sun(img, sx, y, u * 22); earth(d, ex, y, u * 5)
        d.line([sx + u * 24, y, ex - u * 6, y], fill=(80, 90, 130), width=int(u * 0.6))
        k = clamp((lt - 0.4) / max(0.5, self.dur * 0.75)); px = lerp(sx + u * 22, ex - u * 5, k)
        for j in range(10): d.line([px - u * 2 * j, y, px - u * 2 * (j + 1), y], fill=(255, 230 - j * 15, 120 - j * 10), width=int(u * (1.4 - j * 0.1)))
        paste_c(img, glow_disc(u * 3, (255, 240, 180), 0.8, 230), px, y)
        import dynamic
        if self.p.get("seconds"):  # count a duration as minutes + seconds
            sec = int(round(float(self.p["seconds"]) * k)); lab = f"{sec // 60} min {sec % 60:02d} s" if sec >= 60 else f"{sec} s"
        else: lab = dynamic.count_text(self.p.get("label", "8 min"), k)
        d.text((w / 2, h * 0.2), lab, font=mo.ff(None, u * 10), fill=(255, 255, 255), anchor="mm")
        if k >= 1: paste_c(img, glow_disc(u * 7, (255, 240, 180), 0.9, 160), ex, y)
        return img

    # ------------------------------------------------------------ moon_dark
    def setup_moon_dark(self):
        self.bg = starry(self.w, self.h, seed=7)
        r = int(self.u * 26); m = Image.new("RGBA", (r * 2, r * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(m)
        d.ellipse([0, 0, r * 2 - 1, r * 2 - 1], fill=(215, 215, 210))
        rr = random.Random(9)
        for _ in range(9):
            cx, cy, cr = rr.uniform(0.3, 1.7) * r, rr.uniform(0.3, 1.7) * r, rr.uniform(0.08, 0.22) * r
            d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(185, 185, 180), outline=(165, 165, 160), width=2)
        self.moon, self.mr = m, r

    def draw_moon_dark(self, lt):
        w, h, u = self.w, self.h, self.u; T = self.at(0.35); img = self.bg.copy(); d = ImageDraw.Draw(img, "RGBA")
        k = clamp((lt - T) / 0.8)
        if k < 1:
            for i in range(5):  # sun rays from the left
                yy = h * (0.25 + i * 0.12); d.line([0, yy, w * 0.45 * (1 - k), yy], fill=(255, 220, 120), width=int(u * 0.8))
        earth(d, w * 0.15, h * 0.75, u * 7)
        mx, my = w * 0.62, h * 0.47
        moon = self.moon.copy()
        if k > 0:
            dark = Image.new("RGBA", moon.size, (10, 12, 25, int(235 * k))); moon = Image.alpha_composite(moon, Image.composite(dark, Image.new("RGBA", moon.size, (0, 0, 0, 0)), moon.getchannel("A")))
        else: paste_c(img, glow_disc(self.mr * 1.05, (230, 230, 220), 0.25, 90), mx, my)
        paste_c(img, moon, mx, my)
        if k >= 1: d.ellipse([mx - self.mr, my - self.mr, mx + self.mr, my + self.mr], outline=(70, 80, 110), width=2)
        return img

    # ------------------------------------------------------------ freeze
    def setup_freeze(self):
        w, h = self.w, self.h; self.fish = [(self.rng.uniform(0, 1), self.rng.uniform(0.55, 0.92), self.rng.uniform(0.06, 0.14), self.rng.choice([(255, 150, 40), (250, 210, 60), (90, 200, 255)])) for _ in range(6)]
        self.snow = [(self.rng.uniform(0, w), self.rng.uniform(0, h), self.rng.uniform(20, 60)) for _ in range(40)]

    def draw_freeze(self, lt):
        w, h, u = self.w, self.h, self.u; k = clamp((lt - 0.3) / max(0.5, self.dur * 0.8))
        img = Image.new("RGB", (w, h)); d = ImageDraw.Draw(img, "RGBA"); sea = h * 0.32
        d.rectangle([0, 0, w, sea], fill=mix((70, 120, 190), (10, 12, 30), k))
        for i in range(10):
            yy = sea + (h - sea) * i / 10; d.rectangle([0, yy, w, yy + (h - sea) / 10 + 1], fill=mix((30, 110, 190), (6, 30, 80), i / 10))
        for fx, fy, sp, col in self.fish:
            x = ((fx + lt * sp) % 1.2 - 0.1) * w * 0.8; y = h * fy + math.sin(lt * 3 + fx * 9) * u
            d.ellipse([x - u * 3, y - u * 1.5, x + u * 3, y + u * 1.5], fill=col)
            d.polygon([(x - u * 3, y), (x - u * 5.5, y - u * 1.8), (x - u * 5.5, y + u * 1.8)], fill=col)
            d.ellipse([x + u * 1.4, y - u * 0.6, x + u * 2.2, y + u * 0.2], fill=(20, 20, 20))
        ice = (h - sea) * 0.28 * k
        if ice > 1:
            d.rectangle([0, sea, w * 0.8, sea + ice], fill=(215, 240, 255, 240))
            r = random.Random(3)
            for _ in range(int(25 * k)):
                x0 = r.uniform(0, w * 0.8); y0 = sea + r.uniform(0, ice); d.line([x0, y0, x0 + r.uniform(-u * 4, u * 4), y0 + r.uniform(0, u * 3)], fill=(170, 210, 240), width=2)
        for sx, sy, sp in self.snow:
            yy = (sy + lt * sp * u) % sea; d.ellipse([sx * 0.8 - 2, yy - 2, sx * 0.8 + 2, yy + 2], fill=(255, 255, 255, int(255 * k)))
        # thermometer
        tx, ty0, ty1 = w * 0.9, h * 0.12, h * 0.82
        d.rounded_rectangle([tx - u * 3, ty0, tx + u * 3, ty1], radius=u * 3, fill=(245, 245, 250), outline=(40, 40, 60), width=int(u * 0.6))
        d.ellipse([tx - u * 5, ty1 - u * 3, tx + u * 5, ty1 + u * 7], fill=(230, 60, 60), outline=(40, 40, 60), width=int(u * 0.6))
        lv = lerp(0.85, 0.08, k); d.rectangle([tx - u * 1.6, ty0 + (ty1 - ty0) * (1 - lv), tx + u * 1.6, ty1], fill=mix((230, 60, 60), (80, 160, 255), k))
        a, b = float(self.p.get("from", 15)), float(self.p.get("to", -73)); val = lerp(a, b, k)
        d.text((tx, ty0 - u * 5), f"{val:.0f} °C", font=mo.ff(None, u * 6), fill=(255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0))
        return img

    # ------------------------------------------------------------ vents
    def setup_vents(self):
        w, h, u = self.w, self.h, self.u; im = Image.new("RGB", (w, h)); d = ImageDraw.Draw(im, "RGBA")
        for i in range(20):
            yy = h * i / 20; d.rectangle([0, yy, w, yy + h / 20 + 1], fill=mix((10, 40, 80), (2, 6, 18), i / 20))
        d.polygon([(0, h), (0, h * 0.8), (w * 0.2, h * 0.76), (w * 0.45, h * 0.83), (w * 0.7, h * 0.78), (w, h * 0.82), (w, h)], fill=(40, 34, 40))
        self.chim = (w * 0.45, h * 0.35)
        d.polygon([(w * 0.38, h * 0.84), (w * 0.52, h * 0.84), (w * 0.47, h * 0.35), (w * 0.43, h * 0.35)], fill=(70, 50, 45), outline=(30, 20, 20))
        self.bg = im
        self.puffs = [(self.rng.uniform(0, 3), self.rng.uniform(-1, 1)) for _ in range(14)]
        self.worms = [(w * x, self.rng.uniform(0, 6)) for x in (0.2, 0.25, 0.3, 0.6, 0.65, 0.7, 0.76)]
        self.crabs = [(self.rng.uniform(0, 1), self.rng.uniform(0.05, 0.12)) for _ in range(2)]

    def draw_vents(self, lt):
        w, h, u = self.w, self.h, self.u; img = self.bg.copy(); d = ImageDraw.Draw(img, "RGBA")
        cx, cy = self.chim
        paste_c(img, glow_disc(u * 10, (255, 120, 40), 0.9, 140 + int(40 * math.sin(lt * 4))), cx, h * 0.8)
        for off, dx in self.puffs:  # smoke
            s = (lt + off) % 3 / 3; r = u * (2 + 9 * s); x = cx + dx * u * 6 * s + math.sin(lt * 2 + off) * u * 2; y = cy - s * h * 0.32
            d.ellipse([x - r, y - r, x + r, y + r], fill=(30, 28, 32, int(220 * (1 - s))))
        for x, ph in self.worms:  # tube worms
            sway = math.sin(lt * 2 + ph) * u * 2; top = h * 0.66
            d.line([x, h * 0.82, x + sway, top], fill=(235, 235, 230), width=int(u * 1.6))
            d.ellipse([x + sway - u * 1.8, top - u * 2.5, x + sway + u * 1.8, top + u * 1], fill=(220, 40, 60))
        for p0, sp in self.crabs:
            x = ((p0 + lt * sp) % 1) * w; y = h * 0.84
            d.ellipse([x - u * 3, y - u * 2, x + u * 3, y + u * 1.5], fill=(220, 70, 50))
            for sgn in (-1, 1):
                d.line([x + sgn * u * 2.5, y, x + sgn * u * 4.5, y - u * 2], fill=(220, 70, 50), width=int(u * 0.8))
            d.ellipse([x - u * 1.2, y - u * 3, x - u * 0.4, y - u * 2.2], fill=(255, 255, 255)); d.ellipse([x + u * 0.4, y - u * 3, x + u * 1.2, y - u * 2.2], fill=(255, 255, 255))
        for i in range(10):  # bubbles
            s = (lt * 0.4 + i / 10) % 1; x = w * (0.1 + 0.08 * i) + math.sin(lt * 3 + i) * u; y = h * (0.85 - s * 0.85)
            d.ellipse([x - u * 0.8, y - u * 0.8, x + u * 0.8, y + u * 0.8], outline=(150, 200, 255, 160), width=2)
        return img

    # ------------------------------------------------------------ spin
    def setup_spin(self):
        self.bg = starry(self.w, self.h, seed=11)
        def tex(colors, seed):
            r = random.Random(seed); s = 400; im = Image.new("RGB", (s * 2, s)); d = ImageDraw.Draw(im, "RGBA")
            y = 0
            while y < s:
                hh = r.uniform(18, 50); d.rectangle([0, y, s * 2, y + hh], fill=r.choice(colors)); y += hh
            for _ in range(40):
                x0, y0 = r.uniform(0, s * 2), r.uniform(0, s); d.ellipse([x0, y0, x0 + r.uniform(30, 120), y0 + r.uniform(10, 30)], fill=r.choice(colors))
            return im.filter(ImageFilter.GaussianBlur(6))
        self.tex_slow = tex([(232, 186, 106), (214, 160, 90), (240, 205, 140), (200, 140, 80)], 1)
        self.tex_fast = tex([(48, 126, 230), (70, 180, 90), (40, 110, 210), (240, 240, 250)], 2)

    def planet(self, img, tex, cx, cy, r, shift):
        s = int(r * 2); t = tex.resize((s * 2, s)); off = int(shift * s) % s
        crop = t.crop((off, 0, off + s, s)); m = Image.new("L", (s, s), 0); ImageDraw.Draw(m).ellipse([0, 0, s - 1, s - 1], fill=255)
        shade = Image.radial_gradient("L").resize((s, s)).point(lambda v: int(v * 0.55))
        crop = Image.composite(Image.new("RGB", (s, s), (0, 0, 0)), crop, shade)
        img.paste(crop, (int(cx - r), int(cy - r)), m)

    def draw_spin(self, lt):
        w, h, u = self.w, self.h, self.u; img = self.bg.copy(); d = ImageDraw.Draw(img, "RGBA")
        f = mo.ff(None, u * 6)
        self.planet(img, self.tex_slow, w * 0.3, h * 0.5, u * 28, -lt * 0.015)
        self.planet(img, self.tex_fast, w * 0.78, h * 0.5, u * 14, lt * 0.5)
        d.text((w * 0.3, h * 0.88), self.p.get("slow", "Venus"), font=f, fill=(255, 255, 255), anchor="mm")
        d.text((w * 0.78, h * 0.88), self.p.get("fast", "Tierra"), font=f, fill=(255, 255, 255), anchor="mm")
        d.text((w * 0.3, h * 0.1), self.p.get("slow_label", "243 días"), font=mo.ff(None, u * 7), fill=(255, 196, 60), anchor="mm")
        d.text((w * 0.78, h * 0.2), self.p.get("fast_label", "1 día"), font=mo.ff(None, u * 7), fill=(120, 190, 255), anchor="mm")
        # rotation arrows (slow one turns backwards)
        a = (lt * 25) % 360
        d.arc([w * 0.3 - u * 33, h * 0.5 - u * 33, w * 0.3 + u * 33, h * 0.5 + u * 33], 200 - a * 0.1, 250 - a * 0.1, fill=(255, 196, 60), width=int(u))
        d.arc([w * 0.78 - u * 18, h * 0.5 - u * 18, w * 0.78 + u * 18, h * 0.5 + u * 18], a, a + 60, fill=(120, 190, 255), width=int(u))
        return img

    # ------------------------------------------------------------ sunrise_west
    def draw_sunrise_west(self, lt):
        w, h, u = self.w, self.h, self.u; k = clamp((lt - 0.3) / max(0.5, self.dur * 0.7))
        img = Image.new("RGB", (w, h)); d = ImageDraw.Draw(img, "RGBA")
        for i in range(20):
            yy = h * 0.75 * i / 20; d.rectangle([0, yy, w, yy + h * 0.75 / 20 + 1], fill=mix(mix((40, 20, 30), (230, 140, 60), k), mix((90, 40, 30), (255, 200, 110), k), i / 20))
        sx, sy = w * 0.22, lerp(h * 0.85, h * 0.42, mo.ease_out_cubic(k))
        sun(img, sx, sy, u * 9); d = ImageDraw.Draw(img, "RGBA")
        d.polygon([(0, h), (0, h * 0.75), (w * 0.3, h * 0.7), (w * 0.55, h * 0.77), (w * 0.8, h * 0.72), (w, h * 0.76), (w, h)], fill=(110, 60, 35))
        f = mo.ff(None, u * 7)
        d.text((w * 0.12, h * 0.9), "OESTE", font=f, fill=(255, 255, 255), anchor="mm"); d.text((w * 0.88, h * 0.9), "ESTE", font=f, fill=(255, 255, 255, 160), anchor="mm")
        if k > 0.5:
            q = clamp((k - 0.5) / 0.2); paste_c(img, mo._alpha(emoji("🤯", u * 14 * mo.ease_out_back(q)), q), w * 0.7, h * 0.35)
        return img

    # ------------------------------------------------------------ greenhouse
    def setup_greenhouse(self):
        self.bg = starry(self.w, self.h, seed=13)

    def draw_greenhouse(self, lt):
        w, h, u = self.w, self.h, self.u; img = self.bg.copy(); d = ImageDraw.Draw(img, "RGBA")
        R = w * 0.9; cx, cy = w / 2, h + R * 0.72
        d.ellipse([cx - R - u * 12, cy - R - u * 12, cx + R + u * 12, cy + R + u * 12], fill=(250, 200, 90, 110))
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(200, 120, 60))
        top = cy - R; atm = top - u * 12
        for i in range(4):  # sunlight in
            x = w * (0.15 + 0.2 * i); s = (lt * 0.8 + i * 0.25) % 1; y = lerp(0, top, s)
            d.line([x, max(0, y - u * 10), x, y], fill=(255, 230, 80), width=int(u * 1.2))
            d.polygon([(x - u * 1.5, y - u * 2), (x + u * 1.5, y - u * 2), (x, y + u)], fill=(255, 230, 80))
        for i in range(4):  # heat bouncing between ground and atmosphere
            x0 = w * (0.25 + 0.2 * i); s = (lt * 0.7 + i * 0.3) % 2
            y = lerp(top, atm, s) if s < 1 else lerp(atm, top, s - 1)
            pts = [(x0 + math.sin((yy + lt * 40) / (u * 3)) * u * 1.5, yy) for yy in [y + j * u for j in range(0, 8)]]
            d.line(pts, fill=(255, 70, 50), width=int(u))
        k = clamp(lt / max(0.5, self.dur * 0.8))
        d.text((w * 0.5, h * 0.14), f"{lerp(15, 465, mo.ease_out_cubic(k)):.0f} °C", font=mo.ff(None, u * 10), fill=(255, 120, 60), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
        return img

    # ------------------------------------------------------------ journey
    def setup_journey(self):
        self.bg = starry(self.w, self.h, seed=17)

    def draw_journey(self, lt):
        w, h, u = self.w, self.h, self.u; img = self.bg.copy(); d = ImageDraw.Draw(img, "RGBA")
        ex, ey = w * 0.1, h * 0.62
        if self.p.get("target") == "moon":
            sx, sy, rr = w * 0.84, h * 0.45, u * 13
            d.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], fill=(215, 215, 210), outline=(150, 150, 145), width=int(u * 0.6))
            for ox, oy, cr in ((-0.3, -0.2, 0.22), (0.25, 0.2, 0.18), (0.1, -0.45, 0.12)):
                d.ellipse([sx + ox * rr - cr * rr, sy + oy * rr - cr * rr, sx + ox * rr + cr * rr, sy + oy * rr + cr * rr], fill=(185, 185, 180))
            d.text((sx, sy + rr + u * 5), self.p.get("to", "Luna"), font=mo.ff(None, u * 5), fill=(255, 255, 255), anchor="mm")
        else:
            sx, sy, rr = w * 1.05, h * 0.5, u * 30
            sun(img, sx, sy, rr); d = ImageDraw.Draw(img, "RGBA")
        earth(d, ex, ey, u * 6)
        for i in range(30):
            k0 = i / 30; x = lerp(ex + u * 7, sx - rr - u * 2, k0); y = lerp(ey, sy, k0) - math.sin(k0 * math.pi) * h * 0.18
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(150, 160, 200))
        k = clamp((lt - 0.3) / max(0.5, self.dur * 0.85)); x = lerp(ex + u * 7, sx - rr - u * 2, k); y = lerp(ey, sy, k) - math.sin(k * math.pi) * h * 0.18
        veh = self.p.get("vehicle", "✈️"); vi = emoji(veh, u * 12)
        if self.p.get("flip", veh in ("🚗", "🚶", "🏃", "🚲", "🚀")) and vi is not None: vi = vi.transpose(Image.FLIP_LEFT_RIGHT)
        paste_c(img, vi, x, y - u * 3)
        import dynamic
        d.text((w * 0.45, h * 0.14), dynamic.count_text(self.p.get("count", "19 años"), k), font=mo.ff(None, u * 11), fill=(255, 255, 255), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
        f = mo.ff(None, u * 5)
        d.text((ex, ey + u * 10), self.p.get("from", "Tierra"), font=f, fill=(255, 255, 255), anchor="mm")
        return img
