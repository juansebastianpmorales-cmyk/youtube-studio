"""'motion' look for dynamic.py: motion-graphics style inspired by modern explainer Shorts.

  - textured smoke / nebula background with vignette and floating glowing particles
  - white UI cards that spring in (stat cards with a count-up number, text cards)
  - hero icon with rotating light rays and a pulsing glow on title scenes
  - floating "chips" (small pills with an emoji and a label) that fly in around the hero
  - animated bar charts inside a card ("bars")
  - captions that appear word by word, the key word framed by a selection box with handles
  - blur-in transitions, idle bobbing of icons and cards

Storyboard keys (all optional):
  top level:  "look": "motion" (default) | "classic"
              "style": {"card_accent": "#2563EB", "glow": "#FF9A3C", "smoke": "#3A3F55"}
  per scene:  "chips": ["🔥 465 °C", "☁️ CO₂"]          pills around the hero / card
              "bars": {"title": "...", "items": [{"label": "Tierra", "value": 15}, ...], "unit": "°C"}
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import make_video as mv

INTER = ["/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", "/usr/share/fonts/opentype/inter/Inter-Bold.otf"]
INTER_MED = ["/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", "/usr/share/fonts/opentype/inter/Inter-Medium.otf"]

def ff(path, size, fallback=INTER):
    import os
    for p in ([path] if path else []) + fallback + mv.FONTS:
        if p and os.path.exists(p): return ImageFont.truetype(p, int(size))
    return ImageFont.load_default(int(size))

def ease_out_back(t, s=1.6):
    """Spring: fast start, overshoot, then a small settling bounce before it rests at 1.
    `s` sets how springy (1.6 = ~18% overshoot, then ~3% back, then ~0.5% over)."""
    t = min(1.0, max(0.0, t))
    if t >= 1: return 1.0
    decay = 8.8 / max(0.5, s)
    return 1 - math.exp(-decay * t) * math.cos(t * math.pi * 3.2)

def ease_out_cubic(t):
    t = min(1.0, max(0.0, t)); return 1 - (1 - t) ** 3

def rgb(h): return mv.hex2rgb(h)

# ---------------------------------------------------------------- background
def _noise(w, h, rng, octaves=5, base=4):
    acc = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        cells = base * 2 ** o
        small = (rng.random((max(2, int(cells * h / max(w, h))) + 1, cells + 1)) * 255).astype(np.uint8)
        up = np.asarray(Image.fromarray(small, "L").resize((w, h), Image.BICUBIC), np.float32) / 255
        acc += up * amp; tot += amp; amp *= 0.5
    acc /= tot
    return (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)

def smoke_background(w, h, kind, tint, glow, seed=3):
    """Dark textured background. kind 'stars' = nebula + stars, anything else = smoke."""
    rng = np.random.default_rng(seed)
    n1 = _noise(w // 4, h // 4, rng); n2 = _noise(w // 4, h // 4, rng, base=3)
    yy, xx = np.mgrid[0:h // 4, 0:w // 4]
    r = np.hypot((xx - w / 8) / (w / 8), (yy - h / 8) / (h / 8))
    vign = np.clip(1 - 0.55 * r ** 2, 0.25, 1)[..., None]
    if kind == "stars":
        base = np.array([8, 10, 26], np.float32)
        neb1 = np.array([70, 40, 120], np.float32); neb2 = np.array(glow, np.float32) * 0.45
        img = base + (n1 ** 2.2)[..., None] * neb1 + (np.clip(n2 - 0.55, 0, 1) * 2.2)[..., None] * neb2
    else:
        base = np.array([12, 12, 16], np.float32); t = np.array(tint, np.float32)
        img = base + (n1 ** 1.6)[..., None] * t * 0.9 + (n2 ** 3)[..., None] * t * 0.5
    img = np.clip(img * vign, 0, 255).astype(np.uint8)
    out = Image.fromarray(img, "RGB").resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(w / 400))
    if kind == "stars":
        d = ImageDraw.Draw(out); rr = random.Random(seed)
        for _ in range(int(w * h / 3000)):
            x, y, b = rr.randrange(w), rr.randrange(h), rr.randint(90, 255)
            s = rr.choice([0, 0, 0, 1, 1, 2]) * w / 1920
            d.ellipse([x - s, y - s, x + s, y + s], fill=(b, b, min(255, b + 25)))
    return out

class Particles:
    """Soft glowing dots drifting upwards (embers / dust)."""
    def __init__(self, W, H, color, n=34, seed=5):
        rr = random.Random(seed); self.W, self.H = W, H; self.items = []
        self.sprites = {}
        for _ in range(n):
            s = rr.choice([3, 4, 5, 6, 8, 10]) * min(W, H) / 1080
            self.items.append((rr.random() * W, rr.random() * H, rr.uniform(12, 45) * H / 1920, s, rr.random() * 6.28, rr.uniform(0.3, 1)))
        for it in self.items:
            key = round(it[3], 1)
            if key not in self.sprites:
                sz = int(key * 8) + 4; im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
                ImageDraw.Draw(im).ellipse([sz / 2 - key * 1.6, sz / 2 - key * 1.6, sz / 2 + key * 1.6, sz / 2 + key * 1.6], fill=color + (150,))
                im = im.filter(ImageFilter.GaussianBlur(key * 1.2))
                ImageDraw.Draw(im).ellipse([sz / 2 - key * 0.6, sz / 2 - key * 0.6, sz / 2 + key * 0.6, sz / 2 + key * 0.6], fill=(255, 240, 220, 230))
                self.sprites[key] = im
        self.alpha_cache = {}

    def draw(self, frame, t):
        for x, y, v, s, ph, a in self.items:
            yy = (y - v * t) % (self.H + 40) - 20; xx = x + math.sin(t * 0.7 + ph) * 18
            fl = 0.55 + 0.45 * math.sin(t * 2.3 + ph * 3)
            key = round(s, 1); lv = int(fl * a * 8)
            ck = (key, lv)
            if ck not in self.alpha_cache:
                im = self.sprites[key].copy(); f = lv / 8
                im.putalpha(im.getchannel("A").point(lambda q: int(q * f))); self.alpha_cache[ck] = im
            im = self.alpha_cache[ck]
            frame.alpha_composite(im, (int(xx - im.width / 2), int(yy - im.height / 2)))

# ---------------------------------------------------------------- shared pieces
def rounded_card(w, h, radius, fill=(246, 248, 252), shadow=True):
    pad = int(radius * 1.2) if shadow else 0
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad, pad + radius * 0.4, pad + w, pad + h + radius * 0.4], radius, fill=(0, 0, 0, 150))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(radius * 0.6)))
    ImageDraw.Draw(im).rounded_rectangle([pad, pad, pad + w, pad + h], radius, fill=fill + (255,), outline=(255, 255, 255, 255), width=2)
    return im, pad

def emoji_img(ch, size):
    import dynamic
    try:
        ef = ImageFont.truetype(dynamic.EMOJI_FONT, 109)
        g = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((80, 80), ch, font=ef, embedded_color=True, anchor="mm")
        gb = g.getbbox(); g = g.crop(gb) if gb else g
        return g.resize((int(size), max(1, int(size * g.height / max(1, g.width)))), Image.LANCZOS)
    except OSError:
        return None

def wrap_text(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def fit_font(text, path, size, maxw, maxh, lh=1.15):
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    while True:
        f = ff(path, size); lines = wrap_text(d, text, f, maxw)
        if (len(lines) * size * lh <= maxh and all(d.textlength(l, font=f) <= maxw for l in lines)) or size < 18:
            return f, lines, size
        size = int(size * 0.92)

class Anim:
    """A pre-rendered RGBA image with spring entrance, optional bob and per-frame offset."""
    def __init__(self, img, cx, cy, start, kind="spring", dur=0.45, bob=0.0, bob_phase=0.0, rot=0.0, src=None):
        self.img, self.cx, self.cy, self.start, self.kind, self.dur = img, cx, cy, start, kind, dur
        self.bob, self.ph, self.rot, self.src = bob, bob_phase, rot, src  # src = (dx, dy) fly-in origin offset
        self._rot_cache = None

    def pos(self, t):
        k = (t - self.start) / self.dur
        dy = math.sin((t - self.start) * 2.2 + self.ph) * self.bob if k >= 0 else 0
        return k, dy

    def draw(self, frame, t):
        k, dy = self.pos(t)
        if k < 0: return
        img = self.img
        if self.rot:
            if self._rot_cache is None: self._rot_cache = img.rotate(self.rot, Image.BICUBIC, expand=True)
            img = self._rot_cache
        x, y = self.cx, self.cy + dy
        if k < 1:
            if self.kind == "spring":      # rise from below with overshoot + fade
                e = ease_out_back(k); y += (1 - e) * frame.height * 0.06
                img = _alpha(img, min(1, k * 2.5))
            elif self.kind == "pop":
                s = max(0.02, ease_out_back(k, 2.2))
                img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.BILINEAR)
            elif self.kind == "fly" and self.src:
                e = ease_out_cubic(k); x += self.src[0] * (1 - e); y += self.src[1] * (1 - e)
                img = _alpha(img, min(1, k * 3))
            elif self.kind == "fade":
                img = _alpha(img, ease_out_cubic(k))
        frame.alpha_composite(img, (int(x - img.width / 2), int(y - img.height / 2)))

def _alpha(img, f):
    if f >= 1: return img
    im = img.copy(); im.putalpha(im.getchannel("A").point(lambda a: int(a * f))); return im

# ---------------------------------------------------------------- hero (title scenes)
class Hero:
    def __init__(self, ch, cx, cy, size, glow, start):
        self.cx, self.cy, self.start, self.size = cx, cy, start, size
        R = int(size * 2.6)
        rays = Image.new("RGBA", (R, R), (0, 0, 0, 0)); d = ImageDraw.Draw(rays)
        for i in range(14):
            a0 = i * 2 * math.pi / 14; a1 = a0 + math.pi / 28
            d.polygon([(R / 2, R / 2), (R / 2 + R * math.cos(a0), R / 2 + R * math.sin(a0)),
                       (R / 2 + R * math.cos(a1), R / 2 + R * math.sin(a1))], fill=glow + (70,))
        mask = Image.radial_gradient("L").resize((R, R)).point(lambda v: max(0, 255 - v))
        rays.putalpha(Image.composite(rays.getchannel("A"), Image.new("L", (R, R), 0), mask))
        self.rays = rays.filter(ImageFilter.GaussianBlur(size / 40))
        G = int(size * 2.2); gl = Image.new("RGBA", (G, G), (0, 0, 0, 0))
        ImageDraw.Draw(gl).ellipse([G * 0.22, G * 0.22, G * 0.78, G * 0.78], fill=glow + (170,))
        self.glow = gl.filter(ImageFilter.GaussianBlur(size / 5))
        ring = Image.new("RGBA", (G, G), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse([G * 0.08, G * 0.08, G * 0.92, G * 0.92], outline=glow + (110,), width=max(2, int(size / 45)))
        self.ring = ring.filter(ImageFilter.GaussianBlur(2))
        self.icon = emoji_img(ch, size) if ch else None
        self.rot_cache = {}

    def draw(self, frame, t):
        k = (t - self.start) / 0.5
        if k < 0: return
        e = min(1, ease_out_cubic(k))
        ang = int((t * 10) % 360)
        if ang not in self.rot_cache:
            if len(self.rot_cache) > 400: self.rot_cache.clear()
            self.rot_cache[ang] = self.rays.rotate(ang, Image.BILINEAR)
        r = _alpha(self.rot_cache[ang], e)
        frame.alpha_composite(r, (int(self.cx - r.width / 2), int(self.cy - r.height / 2)))
        pulse = 0.85 + 0.15 * math.sin(t * 3)
        frame.alpha_composite(_alpha(self.glow, e * pulse), (int(self.cx - self.glow.width / 2), int(self.cy - self.glow.height / 2)))
        frame.alpha_composite(_alpha(self.ring, e), (int(self.cx - self.ring.width / 2), int(self.cy - self.ring.height / 2)))
        if self.icon is not None:
            s = max(0.02, ease_out_back(k, 2.0)); bob = math.sin(t * 2) * self.size * 0.03
            ic = self.icon if s >= 1 else self.icon.resize((max(1, int(self.icon.width * s)), max(1, int(self.icon.height * s))), Image.BILINEAR)
            frame.alpha_composite(ic, (int(self.cx - ic.width / 2), int(self.cy - ic.height / 2 + bob)))

def chip(text, S, fontpath=None):
    """Small light pill: emoji (first token if it is one) + label."""
    parts = text.split(" ", 1)
    if len(parts) == 1 and not text[:1].isalnum():   # emoji only: a small tile
        return icon_tile(text, int(S * 0.1))
    emo, label = (parts[0], parts[1]) if len(parts) == 2 and not parts[0][:1].isalnum() else (None, text)
    s = S * 0.04; f = ff(fontpath, s)
    d = ImageDraw.Draw(Image.new("RGB", (8, 8))); tw = d.textlength(label, font=f)
    ic = s * 1.6; pad = s * 0.7
    w = int(tw + pad * 2 + (ic + pad * 0.6 if emo else 0)); h = int(s * 2.4)
    card, p = rounded_card(w, h, int(h / 2.6), fill=(240, 242, 248))
    dd = ImageDraw.Draw(card); x = p + pad
    if emo:
        dd.rounded_rectangle([x, p + (h - ic) / 2, x + ic, p + (h + ic) / 2], radius=ic / 4, fill=(38, 44, 66))
        e = emoji_img(emo, ic * 0.75)
        if e is not None: card.alpha_composite(e, (int(x + (ic - e.width) / 2), int(p + (h - e.height) / 2)))
        x += ic + pad * 0.6
    dd.text((x, p + h / 2), label, font=f, fill=(25, 28, 40), anchor="lm")
    return card

def chips_around(texts, cx, cy, rx, ry, start, W, H, fontpath=None):
    out = []; n = len(texts)
    for i, tx in enumerate(texts):
        a = -math.pi / 2 + (i + 0.5) * 2 * math.pi / max(n, 1) + 0.4
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        rot = random.Random(i * 7 + len(tx)).uniform(-9, 9)
        im = chip(tx, min(W, H), fontpath); m = W * 0.02 + im.width / 2   # keep the whole chip on screen
        x = min(max(x, m), W - m)
        out.append(Anim(im, x, y, start + 0.18 * i, "fly", 0.55, bob=H * 0.004, bob_phase=i,
                        rot=rot, src=((x - cx) * 0.9, (y - cy) * 0.9)))
    return out

def title_text(text, W, H, cy, fg, accent, fontpath):
    size = int(min(W, H) * (0.085 if W < H else 0.075))
    f, lines, size = fit_font(text, fontpath, size, W * 0.86, H * 0.22)
    d = ImageDraw.Draw(Image.new("RGB", (8, 8))); lh = int(size * 1.15); sw = max(3, size // 12)
    wmax = int(max(d.textlength(l, font=f) for l in lines)) + sw * 4
    words = text.split(); import dynamic; ki = dynamic.keyword_index(words); kw = words[ki] if ki is not None else None
    top = cy - (lh * len(lines)) / 2; x0 = W / 2 - wmax / 2; sprites = []
    for i, l in enumerate(lines):
        x = x0 + (wmax - d.textlength(l, font=f)) / 2; y = top + i * lh
        for w in l.split(" "):
            ww = int(d.textlength(w, font=f)) + sw * 4; im = Image.new("RGBA", (ww, lh + sw * 4), (0, 0, 0, 0))
            col = rgb(accent) if w == kw else rgb(fg)
            ImageDraw.Draw(im).text((sw * 2, sw * 2), w, font=f, fill=col, stroke_width=sw, stroke_fill=(0, 0, 0))
            sprites.append((im, x - sw * 2 + im.width / 2, y - sw * 2 + im.height / 2, w == kw))
            x += d.textlength(w + " ", font=f)
    return TitleWords(sprites)

class TitleWords:
    """Title that drops in word by word; the key word lands last with a bigger bounce."""
    def __init__(self, sprites): self.sprites, self.start = sprites, 0.0
    def draw(self, frame, t):
        n = len(self.sprites)
        for i, (im, cx, cy, key) in enumerate(self.sprites):
            st = self.start + 0.07 * i + (0.12 if key else 0)
            Anim(im, cx, cy, st, "pop", 0.45 if key else 0.3).draw(frame, t)

# ---------------------------------------------------------------- cards
def card_box(W, H):
    if W < H: return int(W * 0.07), int(H * 0.2), int(W * 0.86), int(H * 0.44)
    return int(W * 0.22), int(H * 0.1), int(W * 0.56), int(H * 0.64)

class StatCard:
    """White card: kicker header, gray label, big count-up number in card_accent."""
    def __init__(self, W, H, kicker, value, label, card_accent, accent, fontpath, start, icon=None):
        self.W, self.H, self.start, self.value = W, H, start, value
        x, y, w, h = card_box(W, H); self.box = (x, y, w, h)
        r = int(min(W, H) * 0.035)
        card, p = rounded_card(w, h, r); d = ImageDraw.Draw(card); self.p = p
        m = int(w * 0.07); hs = int(min(W, H) * 0.04)
        # header: icon badge + kicker
        bx = p + m; by = p + m
        badge = int(hs * 2.1)
        d.rounded_rectangle([bx, by, bx + badge, by + badge], radius=badge // 2, fill=rgb(accent))
        e = emoji_img(icon, badge * 0.6) if icon else None
        if e is not None: card.alpha_composite(e, (int(bx + (badge - e.width) / 2), int(by + (badge - e.height) / 2)))
        if kicker:
            d.text((bx + badge + hs * 0.6, by + badge / 2), kicker, font=ff(fontpath, hs * 1.05), fill=(20, 22, 30), anchor="lm")
        # inner tile
        ty = by + badge + int(hs * 1.1); th = h - (ty - p) - m
        d.rounded_rectangle([p + m * 0.6, ty, p + w - m * 0.6, ty + th], radius=r * 0.7, fill=(233, 237, 245))
        self.tile = (p + m * 0.6, ty, p + w - m * 0.6, ty + th)
        if label:
            lf, ll, ls = fit_font(label, None, hs * 0.95, w - m * 2.4, th * 0.3, 1.2)
            ly = ty + th * 0.12
            for i, l in enumerate(ll):
                d.text((p + w / 2, ly + i * ls * 1.2), l, font=ff(None, ls, INTER_MED), fill=(100, 106, 120), anchor="ma")
            self.num_cy = ty + th * 0.62
        else:
            self.num_cy = ty + th * 0.5
        self.card = card; self.anim = Anim(card, x + w / 2, y + h / 2, start, "spring", 0.5, bob=H * 0.003)
        self.nf, _, self.ns = fit_font(value + "00", fontpath, min(W, H) * 0.2, w - m * 3, th * 0.5)
        self.ca, self.acc = rgb(card_accent), rgb(accent); self.cache = {}

    def events(self):
        x, y, w, h = self.box; t = self.start + 1.2
        pos = (x + w / 2, y - self.p + self.num_cy)
        return [{"t": t, "burst": pos, "n": 22, "sound": "sparkle"}, {"t": t, "shake": 7, "dur": 0.3, "sound": None}]

    def num(self, txt):
        if txt not in self.cache:
            d = ImageDraw.Draw(Image.new("RGB", (8, 8))); w = int(d.textlength(txt, font=self.nf)) + 20
            im = Image.new("RGBA", (w, int(self.ns * 1.4)), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((w / 2, im.height / 2), txt, font=self.nf, fill=self.ca, anchor="mm")
            if len(self.cache) > 300: self.cache.clear()
            self.cache[txt] = im
        return self.cache[txt]

    def draw(self, frame, t):
        import dynamic
        k, dy = self.anim.pos(t)
        if k < 0: return
        self.anim.draw(frame, t)
        if k < 0.6: return
        x, y, w, h = self.box
        yoff = (1 - ease_out_back(k)) * frame.height * 0.06 if k < 1 else 0
        kc = (t - self.start - 0.3) / 0.9
        im = self.num(dynamic.count_text(self.value, max(0, kc)))
        cy = y - self.p + self.num_cy + dy + yoff
        if kc >= 1:  # highlight ring once the number lands
            q = min(1, (kc - 1) / 0.25); a = int(255 * q)
            ov = Image.new("RGBA", (im.width + 40, im.height + 10), (0, 0, 0, 0))
            ImageDraw.Draw(ov).rounded_rectangle([2, 2, ov.width - 3, ov.height - 3], radius=18, outline=self.acc + (a,), width=5)
            frame.alpha_composite(ov, (int(x + w / 2 - ov.width / 2), int(cy - ov.height / 2)))
        frame.alpha_composite(im, (int(x + w / 2 - im.width / 2), int(cy - im.height / 2)))

def text_card(W, H, kicker, text, accent, fontpath, start, icon=None):
    x, y, w, h = card_box(W, H); r = int(min(W, H) * 0.035)
    card, p = rounded_card(w, h, r); d = ImageDraw.Draw(card)
    m = int(w * 0.08); hs = int(min(W, H) * 0.04); top = p + m
    if kicker:
        badge = int(hs * 2.1)
        d.rounded_rectangle([p + m, top, p + m + badge, top + badge], radius=badge // 2, fill=rgb(accent))
        e = emoji_img(icon, badge * 0.6) if icon else None
        if e is not None: card.alpha_composite(e, (int(p + m + (badge - e.width) / 2), int(top + (badge - e.height) / 2)))
        d.text((p + m + badge + hs * 0.6, top + badge / 2), kicker, font=ff(fontpath, hs * 1.05), fill=(20, 22, 30), anchor="lm")
        top += badge + hs
    f, lines, s = fit_font(text, fontpath, min(W, H) * 0.08, w - m * 2, h - (top - p) - m)
    lh = s * 1.15; yy = top + ((h + p - m) - top - lh * len(lines)) / 2
    for i, l in enumerate(lines):
        d.text((p + w / 2, yy + i * lh), l, font=f, fill=(20, 22, 30), anchor="ma")
    return Anim(card, x + w / 2, y + h / 2, start, "spring", 0.5, bob=H * 0.003)

class BarsCard:
    def __init__(self, W, H, spec, card_accent, accent, fontpath, start):
        self.start = start; x, y, w, h = card_box(W, H); self.box = (x, y, w, h)
        r = int(min(W, H) * 0.035); card, p = rounded_card(w, h, r); d = ImageDraw.Draw(card); self.p = p
        m = int(w * 0.07); hs = int(min(W, H) * 0.036)
        if spec.get("title"): d.text((p + m, p + m), spec["title"], font=ff(fontpath, hs), fill=(20, 22, 30))
        items = spec.get("items", [])[:8]; n = max(1, len(items))
        vals = [float(it["value"]) for it in items] or [1]
        vmax, vmin = max(0.0, max(vals)), min(0.0, min(vals)); vmax = vmax if vmax > vmin else vmin + 1
        self.area = (p + m, p + m + hs * 2.2, p + w - m, p + h - m - hs * 1.8)
        ax0, ay0, ax1, ay1 = self.area; gap = (ax1 - ax0) / n
        lf = ff(None, hs * 0.75, INTER_MED)
        for i, it in enumerate(items):
            d.text((ax0 + gap * (i + 0.5), ay1 + hs * 0.4), str(it["label"]), font=lf, fill=(90, 96, 110), anchor="ma")
        self.card = card; self.anim = Anim(card, x + w / 2, y + h / 2, start, "spring", 0.5)
        self.items, self.vmax, self.vmin, self.gap, self.unit = items, vmax, vmin, gap, spec.get("unit", "")
        self.hs = hs
        self.ca, self.acc, self.vf = rgb(card_accent), rgb(accent), ff(fontpath, hs * 0.8)

    def draw(self, frame, t):
        k, _ = self.anim.pos(t)
        if k < 0: return
        self.anim.draw(frame, t)
        if k < 1: return
        x, y, w, h = self.box; ox, oy = x - self.p, y - self.p
        ax0, ay0, ax1, ay1 = self.area; d = ImageDraw.Draw(frame)
        for i, it in enumerate(self.items):
            g = ease_out_back((t - self.start - 0.5 - i * 0.12) / 0.6, 1.2)
            if g <= 0: continue
            v = float(it["value"]); span = (ay1 - ay0 - self.hs * (3.8 if self.vmin < 0 else 2.4)); scale = span / (self.vmax - self.vmin)
            zero = oy + ay1 - self.hs * 1.6 + self.vmin * scale if self.vmin < 0 else oy + ay1
            bh = abs(v) * scale * g
            cx = ox + ax0 + self.gap * (i + 0.5); bw = self.gap * 0.55
            col = self.acc if it.get("highlight") else self.ca
            y0, y1 = (zero - bh, zero) if v >= 0 else (zero, zero + bh)
            if bh >= 2: d.rounded_rectangle([cx - bw / 2, y0, cx + bw / 2, y1], radius=int(min(bw / 5, bh / 2)), fill=col)
            if self.vmin < 0: d.line([ox + ax0, zero, ox + ax1, zero], fill=(150, 156, 170), width=2)
            if g > 0.9:
                lab = f"{it['value']}{self.unit}"
                if v >= 0: d.text((cx, y0 - 8), lab, font=self.vf, fill=(20, 22, 30), anchor="md")
                else: d.text((cx, y1 + 8), lab, font=self.vf, fill=(20, 22, 30), anchor="ma")

def icon_tile(ch, size):
    import dynamic
    return dynamic.emoji_tile(ch, size)

# ---------------------------------------------------------------- captions with selection box
class BoxCaptions:
    """Words appear as they are spoken; the key word sits in a blue selection box with handles."""
    def __init__(self, W, H, fg, fontpath, y):
        self.W, self.H, self.y = W, H, y
        self.f = ff(fontpath, min(W, H) * (0.062 if W < H else 0.058)); self.fg = rgb(fg)
        self.items, self.cache = [], {}

    def add(self, t0, groups):
        for gi, g in enumerate(groups):
            start = t0 + g[0][0]
            end = t0 + (groups[gi + 1][0][0] if gi + 1 < len(groups) else g[-1][1] + 0.3)
            self.items.append((start, end, [w[2] for w in g], [t0 + w[0] for w in g]))

    def render(self, words, nvis, boxk):
        key = (tuple(words), nvis, round(boxk, 1))
        if key in self.cache: return self.cache[key]
        import dynamic, re
        f = self.f; d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        clean = [re.sub(r"[;:]$", "", w) for w in words]
        ki = dynamic.keyword_index(words)
        sp = d.textlength(" ", font=f); ws = [d.textlength(w, font=f) for w in clean]
        while sum(ws) + sp * len(ws) > self.W * 0.9 and f.size > 20:
            f = ff(None, f.size * 0.9); ws = [d.textlength(w, font=f) for w in clean]; sp = d.textlength(" ", font=f)
        pad = f.size * 0.22; tw = int(sum(ws) + sp * (len(ws) - 1) + pad * 4); h = int(f.size * 1.9)
        im = Image.new("RGBA", (tw, h), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); x = pad * 2; cy = h / 2
        for i, (w, ww) in enumerate(zip(clean, ws)):
            if i < nvis:
                if i == ki and boxk > 0:
                    bx0, by0, bx1, by1 = x - pad, cy - f.size * 0.62, x + ww + pad, cy + f.size * 0.62
                    a = int(255 * min(1, boxk))
                    dd.rectangle([bx0, by0, bx1, by1], fill=(30, 58, 138, int(a * 0.55)), outline=(59, 130, 246, a), width=max(2, f.size // 22))
                    hs = max(4, f.size // 9)
                    for hx, hy in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
                        dd.rectangle([hx - hs, hy - hs, hx + hs, hy + hs], fill=(255, 255, 255, a), outline=(59, 130, 246, a), width=2)
                dd.text((x, cy), w, font=f, fill=self.fg + (255,), anchor="lm", stroke_width=max(2, f.size // 16), stroke_fill=(0, 0, 0, 200))
            x += ww + sp
        if len(self.cache) > 600: self.cache.clear()
        self.cache[key] = im
        return im

    def draw(self, frame, t):
        import dynamic
        for s, e, words, starts in self.items:
            if s <= t < e:
                nvis = sum(1 for st in starts if st <= t + 0.03)
                ki = dynamic.keyword_index(words)
                boxk = (t - starts[ki]) / 0.18 if ki is not None and ki < nvis else 0
                im = self.render(words, nvis, min(1.0, boxk))
                bump = (t - starts[nvis - 1]) / 0.14 if nvis else 1  # bounce when a new word appears
                if 0 <= bump < 1:
                    sc = 1 + 0.07 * (1 - bump); im = im.resize((int(im.width * sc), int(im.height * sc)), Image.BILINEAR)
                k = (t - s) / 0.15; y = self.y + (1 - ease_out_cubic(k)) * 14 if k < 1 else self.y
                frame.alpha_composite(im, (int(self.W / 2 - im.width / 2), int(y - im.height / 2)))
                return
