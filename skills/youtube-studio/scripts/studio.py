"""The 'studio' look: flat 2D cartoon world with a talking host, plus 3D planets (globe3d.py).

  - backgrounds: "studio" (orange acoustic-panel wall, desk, lamp, plant), "stage" (spotlight
    rays on a warm stage), "stars" (space). Slightly blurred so the foreground pops.
  - Host: the channel's own cartoon presenter (curly hair, round glasses, teal hoodie with a
    planet badge). Lip-sync from the voice loudness, blinks, idle bob, poses:
    talk, wave, point, cheer, think, shrug, shock.
  - ChunkCaptions: 2-3 words at a time, UPPERCASE, heavy font, key word in yellow.

Scene keys (storyboard): "host": "wave" | {"pose": "point", "pos": "center"|"right"|"left"} | false
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import motion as mo

BLACK_FONT = ["/usr/share/fonts/opentype/inter/InterDisplay-Black.otf", "/usr/share/fonts/opentype/inter/Inter-Black.otf"]
INK = (28, 26, 46)

# ------------------------------------------------------------------ backgrounds
def background(kind, w, h, seed=2):
    return layers(kind, w, h, seed)[0]

def layers(kind, w, h, seed=2):
    """(far, mid): far is the RGB back wall/sky, mid an RGBA layer (desk, props) that moves faster."""
    if kind == "stage": return _stage(w, h), None
    if kind in ("stars", "space"): return mo.smoke_background(w, h, "stars", (58, 63, 85), (255, 154, 60)), None
    return _studio(w, h, seed)

def _grad(w, h, top, bot):
    g = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top, np.float32) * (1 - g) + np.array(bot, np.float32) * g
    return Image.fromarray(np.repeat(a, w, 1).astype(np.uint8), "RGB")

def _studio(w, h, seed):
    rng = random.Random(seed); S = min(w, h)
    img = _grad(w, h, (22, 24, 46), (44, 36, 58)); d = ImageDraw.Draw(img, "RGBA")
    wall_bottom = h * 0.66
    cell = S * 0.215; gap = S * 0.022; x0 = -cell * 0.3
    y = h * 0.02
    while y < wall_bottom - cell * 0.4:
        x = x0 + (rng.random() * cell * 0.2 if False else 0)
        while x < w:
            c = rng.choice([(222, 110, 62), (214, 100, 56), (230, 122, 70)])
            r = cell * 0.06
            d.rounded_rectangle([x, y, x + cell, y + cell], r, fill=c)
            d.rounded_rectangle([x + cell * 0.08, y + cell * 0.08, x + cell * 0.92, y + cell * 0.92], r, fill=tuple(int(v * 0.93) for v in c))
            d.line([x + r, y + 2, x + cell - r, y + 2], fill=(255, 190, 140, 120), width=max(2, int(S / 300)))
            x += cell + gap
        y += cell + gap
    # warm light from the upper left
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([-w * 0.3, -h * 0.25, w * 0.7, h * 0.45], fill=(255, 170, 90, 70))
    img.paste(glow.filter(ImageFilter.GaussianBlur(S * 0.12)), (0, 0), glow.filter(ImageFilter.GaussianBlur(S * 0.12)))
    far = img.filter(ImageFilter.GaussianBlur(S / 200))      # far layer: a bit softer (depth of field)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img, "RGBA")
    # desk
    top = wall_bottom
    d.rectangle([0, top, w, h], fill=(96, 56, 36))
    d.rectangle([0, top, w, top + h * 0.035], fill=(178, 112, 66))
    d.line([0, top + h * 0.035, w, top + h * 0.035], fill=(70, 40, 26), width=max(3, int(S / 150)))
    for i in range(7):
        yy = top + h * 0.06 + i * h * 0.045
        d.line([0, yy, w, yy + rng.uniform(-4, 4)], fill=(84, 48, 30), width=max(2, int(S / 260)))
    # lamp (left) and plant (right) on the desk
    lx = w * 0.12; ly = top
    d.polygon([(lx - S * 0.06, ly), (lx + S * 0.06, ly), (lx + S * 0.04, ly - S * 0.02), (lx - S * 0.04, ly - S * 0.02)], fill=(40, 40, 60))
    d.line([lx, ly - S * 0.02, lx + S * 0.05, ly - S * 0.2], fill=(40, 40, 60), width=int(S * 0.012))
    d.line([lx + S * 0.05, ly - S * 0.2, lx + S * 0.12, ly - S * 0.26], fill=(40, 40, 60), width=int(S * 0.012))
    d.polygon([(lx + S * 0.08, ly - S * 0.32), (lx + S * 0.2, ly - S * 0.24), (lx + S * 0.15, ly - S * 0.17), (lx + S * 0.05, ly - S * 0.25)], fill=(255, 200, 90))
    lg = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(lg).ellipse([lx - S * 0.05, ly - S * 0.4, lx + S * 0.35, ly - S * 0.05], fill=(255, 210, 120, 90))
    lg = lg.filter(ImageFilter.GaussianBlur(S * 0.06)); img.alpha_composite(lg); d = ImageDraw.Draw(img, "RGBA")
    px = w * 0.9
    d.polygon([(px - S * 0.06, ly), (px + S * 0.06, ly), (px + S * 0.075, ly - S * 0.1), (px - S * 0.075, ly - S * 0.1)], fill=(210, 90, 60))
    for a in (-60, -30, 0, 25, 55):
        ra = math.radians(a - 90); ex, ey = px + math.cos(ra) * S * 0.16, ly - S * 0.1 + math.sin(ra) * S * 0.16
        d.line([px, ly - S * 0.1, ex, ey], fill=(40, 120, 70), width=int(S * 0.012))
        d.ellipse([ex - S * 0.035, ey - S * 0.022, ex + S * 0.035, ey + S * 0.022], fill=(60, 160, 90))
    return far, img.filter(ImageFilter.GaussianBlur(S / 500))

def _stage(w, h):
    S = min(w, h); cx, cy = w * 0.5, h * 0.3
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - cx) / (S * 1.1)) ** 2 + ((yy - cy) / (S * 1.1)) ** 2)
    c0, c1, c2 = np.array([255, 196, 120]), np.array([232, 110, 60]), np.array([120, 38, 34])
    k = np.clip(r, 0, 1)[..., None]
    col = np.where(k < 0.5, c0 * (1 - k * 2) + c1 * (k * 2), c1 * (1 - (k - 0.5) * 2) + c2 * ((k - 0.5) * 2))
    ang = np.arctan2(yy - cy, xx - cx); rays = (np.sin(ang * 9) > 0.35).astype(np.float32)[..., None]
    col = col * (1 + 0.09 * rays)
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    fy = h * 0.78
    d.rectangle([0, fy, w, h], fill=(110, 40, 34, 255))
    sp = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(sp).ellipse([w * 0.15, fy - h * 0.03, w * 0.85, fy + h * 0.09], fill=(255, 170, 110, 150))
    sp = sp.filter(ImageFilter.GaussianBlur(S * 0.04)); img.paste(sp, (0, 0), sp)
    for bx in (0.18, 0.82):   # light beams from above
        beam = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(beam).polygon([(w * bx - S * 0.03, 0), (w * bx + S * 0.03, 0), (w * 0.5 + (bx - 0.5) * w * 0.25 + S * 0.25, fy), (w * 0.5 + (bx - 0.5) * w * 0.25 - S * 0.25, fy)], fill=(255, 230, 190, 45))
        beam = beam.filter(ImageFilter.GaussianBlur(S * 0.03)); img.paste(beam, (0, 0), beam)
    return img.filter(ImageFilter.GaussianBlur(S / 300))

# ------------------------------------------------------------------ host
POSES = {   # (shoulder angle, forearm angle) per arm: 0 = hanging down, 90 = sideways out, 180 = straight up
    "idle":  ((12, 8), (12, 8)),
    "talk":  ((14, 8), (35, 95)),
    "wave":  ((12, 8), (150, 160)),
    "point": ((125, 128), (14, 8)),
    "cheer": ((150, 168), (150, 168)),
    "think": ((14, 8), (60, -150)),
    "shrug": ((48, 115), (48, 115)),
    "shock": ((28, 172), (28, 172)),
    "saber": ((30, 95), (60, 165)),
}
SABER = (80, 190, 255)

def host_layout(sc, W, H):
    """Where the host stands this scene: (pos, pose) or None."""
    h = sc.get("host", True)
    if h is False or h is None: return None
    spec = h if isinstance(h, dict) else ({"pose": h} if isinstance(h, str) else {})
    content = sc.get("anim") or sc.get("stat") or sc.get("bars") or (sc.get("text") and not sc.get("title")) or sc.get("circles")
    pos = spec.get("pos", "right" if content else "center")
    pose = spec.get("pose", "talk" if content else ("wave" if sc.get("title") else "talk"))
    col = spec.get("color")
    return pos, pose, (tuple(int(col.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) if col else None)

def caption_y(layout, W, H):
    if W > H: return H * 0.88
    if layout and layout[0] == "center": return H * 0.85
    return H * 0.705

class Host:
    """Original cartoon presenter, drawn each frame at 2x and smoothed."""
    def __init__(self, W, H, pos, pose, start, env, enter=True, fps=30):
        tall = H > W
        if pos == "center": self.s = min(W, H) * (0.16 if tall else 0.12); self.cx, self.cy = W * 0.5, H * (0.55 if tall else 0.36)
        elif pos == "left": self.s = min(W, H) * 0.115; self.cx, self.cy = W * (0.2 if tall else 0.1), H * (0.83 if tall else 0.66)
        else: self.s = min(W, H) * 0.115; self.cx, self.cy = W * (0.8 if tall else 0.9), H * (0.83 if tall else 0.66)
        self.pose, self.start, self.env, self.enter, self.fps = pose, start, env, enter, fps
        # the busy arm always faces the content: pointing uses the left arm, the blade the right one
        self.flip = (pos == "left" and pose == "point") or (pos == "right" and pose == "saber")
        self.bust = pos != "center"
        self.saber_col = SABER; self._hand = None

    def amp(self, t):
        a = self.env.get("a")
        if a is None: return 0.0
        i = int(t * self.env.get("fps", self.fps))
        return float(a[i]) if 0 <= i < len(a) else 0.0

    def draw(self, frame, t):
        lt = t - self.start
        if lt < 0: return
        k = mo.ease_out_back(min(1, lt / 0.45), 1.7) if self.enter else 1.0
        if k <= 0.02: return
        im = self.render(t, lt)
        if self.flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
        if k != 1: im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.BILINEAR)
        s = self.s; bob = math.sin(t * 2.4) * s * 0.03
        # canvas origin: head centre sits at (2.5s, 1.5s) of the 5s x 6.6s canvas
        ox, oy = self.cx - 2.5 * s * k, self.cy - 1.5 * s * k + bob + (1 - min(1, k)) * s
        frame.alpha_composite(im, (int(ox), int(oy)))
        if self.pose == "saber" and self._hand: self.draw_blade(frame, t, lt, ox, oy, k, im.width)

    IGNITE = 0.45
    def saber_angles(self, lt):
        """Right arm while holding the blade: slow guard sway plus a big swing every ~2.6 s."""
        sw = math.sin(lt * 1.9); swing = max(0.0, math.sin(lt * 2.4 - 1.2)) ** 6
        lift = 45 if getattr(self, "bust", False) else 0      # only the upper body shows: hold it higher
        return 50 + lift + 16 * sw + 40 * swing, 150 + 25 * math.sin(lt * 1.9 + 0.7) - 95 * swing * (0.5 if lift else 1)

    def events(self):
        if self.pose != "saber": return []
        t = self.start + self.IGNITE
        return [{"t": t, "sound": "saber"}, {"t": t, "shake": 7, "dur": 0.3}]

    def draw_blade(self, frame, t, lt, ox, oy, k, imw):
        """Glowing energy blade from the host's hand: ignites with a springy extension, flickers, leaves a trail."""
        ign = mo.ease_out_back((lt - self.IGNITE) / 0.35, 1.4)
        if ign <= 0.01: return
        s = self.s * k; hx, hy = self._hand
        if self.flip: hx = imw / k - hx
        hx, hy = ox + hx * k, oy + hy * k
        L = 2.8 * s * ign; flick = 1 + 0.06 * math.sin(t * 47) + 0.04 * math.sin(t * 23)
        def tip(a):
            dx, dy = math.sin(a), math.cos(a)
            if self.flip: dx = -dx
            return (hx + dx * s * 0.36, hy + dy * s * 0.36), (hx + dx * (s * 0.36 + L), hy + dy * (s * 0.36 + L))
        trail = [(self.saber_angles(lt - dt)[1], al) for dt, al in ((0.1, 0.18), (0.05, 0.35))] + [(self.saber_angles(lt)[1], 1.0)]
        pad = int(s * 0.6); pts = []
        for a, _ in trail: pts += list(tip(math.radians(a)))
        x0 = int(min(p[0] for p in pts)) - pad; y0 = int(min(p[1] for p in pts)) - pad
        x1 = int(max(p[0] for p in pts)) + pad; y1 = int(max(p[1] for p in pts)) + pad
        glow = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
        core = Image.new("RGBA", glow.size, (0, 0, 0, 0)); c = ImageDraw.Draw(core)
        col = self.saber_col
        for a, al in trail:
            (bx, by), (ex, ey) = tip(math.radians(a))
            seg = [bx - x0, by - y0, ex - x0, ey - y0]
            g.line(seg, fill=col + (int(170 * al),), width=max(4, int(s * 0.55 * flick)))
            if al == 1.0:
                c.line(seg, fill=tuple(min(255, v + 90) for v in col) + (255,), width=max(3, int(s * 0.2 * flick)))
                c.line(seg, fill=(255, 255, 255, 255), width=max(2, int(s * 0.08)))
                r_ = s * 0.04
                c.ellipse([seg[2] - r_, seg[3] - r_, seg[2] + r_, seg[3] + r_], fill=(255, 255, 255, 255))
        glow = glow.filter(ImageFilter.GaussianBlur(s * 0.16)); glow.alpha_composite(core)
        frame.alpha_composite(glow, (x0, y0))

    def render(self, t, lt):
        s0 = self.s; Q = 2; s = s0 * Q
        Wc, Hc = int(5 * s), int(6.6 * s)
        im = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        hx, hy = 2.5 * s, 1.5 * s
        amp = self.amp(t); talk = min(1.0, amp * 1.4)
        ow = max(2, int(s * 0.07))
        skin, hood, hood_d, hair, jeans = (241, 188, 140), (24, 156, 146), (16, 120, 112), (92, 52, 30), (46, 56, 92)
        # floor shadow
        d.ellipse([hx - s * 1.2, hy + s * 4.85, hx + s * 1.2, hy + s * 5.1], fill=(0, 0, 0, 60))
        # legs + shoes
        for sg in (-1, 1):
            lx = hx + sg * s * 0.38
            d.line([lx, hy + s * 3.3, lx + sg * s * 0.05, hy + s * 4.7], fill=INK, width=int(s * 0.36) + ow * 2)
            d.line([lx, hy + s * 3.3, lx + sg * s * 0.05, hy + s * 4.7], fill=jeans, width=int(s * 0.36))
            d.rounded_rectangle([lx - s * 0.28 + sg * s * 0.12, hy + s * 4.62, lx + s * 0.28 + sg * s * 0.12, hy + s * 4.95], s * 0.14, fill=(245, 245, 250), outline=INK, width=ow)
        # arms behind the body? no: draw body first, then arms in front
        pose = POSES.get(self.pose, POSES["talk"])
        arms = []
        for side, (sa, fa) in zip((-1, 1), pose):
            if self.pose == "talk" and side == 1:
                sa += 10 * math.sin(lt * 3.1) * (0.4 + talk); fa += 25 * math.sin(lt * 3.1 + 0.6) * (0.4 + talk)
            if self.pose == "wave" and side == 1: fa += 22 * math.sin(lt * 9)
            if self.pose == "cheer": sa += 8 * math.sin(lt * 7 + side); fa += 10 * math.sin(lt * 7 + side)
            if self.pose == "point" and side == -1: sa += 3 * math.sin(lt * 4); fa += 4 * math.sin(lt * 4)
            if self.pose == "shrug": sa += 6 * math.sin(lt * 2.5)
            if self.pose == "saber" and side == 1: sa, fa = self.saber_angles(lt)
            arms.append((side, sa, fa))
        # body (hoodie)
        top, bot = hy + s * 1.0, hy + s * 3.45
        body = [(hx - s * 0.72, top + s * 0.15), (hx + s * 0.72, top + s * 0.15), (hx + s * 0.86, bot), (hx - s * 0.86, bot)]
        d.rounded_rectangle([hx - s * 0.9, top, hx + s * 0.9, bot], s * 0.45, fill=hood, outline=INK, width=ow)
        d.rounded_rectangle([hx - s * 0.62, bot - s * 0.85, hx + s * 0.62, bot - s * 0.35], s * 0.2, fill=hood_d, outline=INK, width=max(1, ow // 2))  # pocket
        # planet badge
        bx, by, br = hx + s * 0.38, top + s * 0.75, s * 0.2
        d.ellipse([bx - br, by - br, bx + br, by + br], fill=(255, 205, 60), outline=INK, width=max(1, ow // 2))
        d.arc([bx - br * 1.7, by - br * 0.55, bx + br * 1.7, by + br * 0.55], -20, 200, fill=(255, 245, 220), width=max(2, int(s * 0.04)))
        # hood collar
        d.chord([hx - s * 0.75, top - s * 0.25, hx + s * 0.75, top + s * 0.45], 0, 180, fill=hood_d, outline=INK, width=ow)
        # head
        r = s
        for cx_, cy_, rr in ((-0.75, -0.55, 0.42), (-0.4, -0.85, 0.45), (0.05, -0.98, 0.47), (0.5, -0.85, 0.45), (0.82, -0.5, 0.4),
                             (-0.95, -0.1, 0.32), (0.97, -0.08, 0.3)):
            d.ellipse([hx + cx_ * r - rr * r, hy + cy_ * r - rr * r, hx + cx_ * r + rr * r, hy + cy_ * r + rr * r], fill=hair, outline=INK, width=ow)
        tilt = math.sin(lt * 1.7) * 0.03 * r + talk * 0.04 * r
        d.ellipse([hx - r * 0.92, hy - r * 0.88 + tilt, hx + r * 0.92, hy + r * 0.92 + tilt], fill=skin, outline=INK, width=ow)
        for cx_, cy_, rr in ((-0.5, -0.72, 0.3), (-0.12, -0.82, 0.33), (0.28, -0.8, 0.32), (0.62, -0.62, 0.28)):   # fringe
            d.ellipse([hx + cx_ * r - rr * r, hy + cy_ * r - rr * r + tilt, hx + cx_ * r + rr * r, hy + cy_ * r + rr * r + tilt], fill=hair)
        hyt = hy + tilt
        # cheeks
        for sg in (-1, 1):
            d.ellipse([hx + sg * r * 0.55 - r * 0.15, hyt + r * 0.3 - r * 0.09, hx + sg * r * 0.55 + r * 0.15, hyt + r * 0.3 + r * 0.09], fill=(240, 140, 130, 150))
        # eyes behind round glasses, with blinks
        blink = (t % 3.7) < 0.12
        surprised = self.pose in ("shock", "cheer")
        for sg in (-1, 1):
            ex, ey = hx + sg * r * 0.36, hyt + r * 0.02
            if blink: d.line([ex - r * 0.1, ey, ex + r * 0.1, ey], fill=INK, width=max(2, int(r * 0.06)))
            else:
                ew, eh = r * (0.1 if not surprised else 0.12), r * (0.13 if not surprised else 0.16)
                d.ellipse([ex - ew, ey - eh, ex + ew, ey + eh], fill=INK)
                d.ellipse([ex - ew * 0.2, ey - eh * 0.75, ex + ew * 0.5, ey - eh * 0.2], fill=(255, 255, 255))
            gr = r * 0.27
            d.ellipse([ex - gr, ey - gr, ex + gr, ey + gr], outline=INK, width=max(2, int(r * 0.07)))
            by_ = ey - gr - r * (0.12 + (0.08 if surprised else 0) + 0.05 * talk)
            d.arc([ex - r * 0.2, by_ - r * 0.06, ex + r * 0.2, by_ + r * 0.1], 200, 340, fill=hair, width=max(2, int(r * 0.07)))
        d.line([hx - r * 0.09, hyt, hx + r * 0.09, hyt], fill=INK, width=max(2, int(r * 0.06)))
        # mouth: lip-sync from the voice loudness
        my = hyt + r * 0.48
        if self.pose == "shock":
            d.ellipse([hx - r * 0.13, my - r * 0.1, hx + r * 0.13, my + r * 0.2], fill=(120, 30, 40), outline=INK, width=ow)
        elif talk > 0.08:
            mh = r * (0.06 + 0.24 * talk); mw = r * (0.22 - 0.05 * talk)
            d.chord([hx - mw, my - mh * 0.4, hx + mw, my + mh], 0, 180, fill=(120, 30, 40), outline=INK, width=ow)
            d.ellipse([hx - mw * 0.5, my + mh * 0.35, hx + mw * 0.5, my + mh * 0.85], fill=(230, 110, 110))
            d.line([hx - mw, my + mh * 0.3, hx + mw, my + mh * 0.3], fill=INK, width=ow)
        else:
            d.arc([hx - r * 0.24, my - r * 0.2, hx + r * 0.24, my + r * 0.14], 20, 160, fill=INK, width=max(2, int(r * 0.07)))
        # arms (in front of the body)
        for side, sa, fa in arms:
            shx, shy = hx + side * s * 0.72, top + s * 0.35
            a1 = math.radians(sa); a2 = math.radians(fa)
            ex_, ey_ = shx + side * math.sin(a1) * s * 0.95, shy + math.cos(a1) * s * 0.95
            hx_, hy_ = ex_ + side * math.sin(a2) * s * 0.85, ey_ + math.cos(a2) * s * 0.85
            for wdt, col in ((int(s * 0.3) + ow * 2, INK), (int(s * 0.3), hood)):
                d.line([shx, shy, ex_, ey_, hx_, hy_], fill=col, width=wdt, joint="curve")
            hr = s * 0.19
            if self.pose == "saber" and side == 1:   # the hilt, gripped in this hand
                dx_, dy_ = side * math.sin(a2), math.cos(a2)
                hb = [hx_ - dx_ * s * 0.2, hy_ - dy_ * s * 0.2, hx_ + dx_ * s * 0.36, hy_ + dy_ * s * 0.36]
                d.line(hb, fill=INK, width=int(s * 0.2) + ow * 2); d.line(hb, fill=(185, 190, 200), width=int(s * 0.2))
                d.line([hb[0] + dx_ * s * 0.1, hb[1] + dy_ * s * 0.1, hb[0] + dx_ * s * 0.2, hb[1] + dy_ * s * 0.2], fill=(40, 40, 50), width=int(s * 0.2))
                self._hand = (hx_ / Q, hy_ / Q)
            d.ellipse([hx_ - hr, hy_ - hr, hx_ + hr, hy_ + hr], fill=skin, outline=INK, width=ow)
            if self.pose == "point" and side == -1:   # index finger
                fx_, fy_ = hx_ + side * math.sin(a2) * s * 0.3, hy_ + math.cos(a2) * s * 0.3
                d.line([hx_, hy_, fx_, fy_], fill=INK, width=int(s * 0.12) + ow); d.line([hx_, hy_, fx_, fy_], fill=skin, width=int(s * 0.12))
        return im.resize((int(Wc / Q), int(Hc / Q)), Image.LANCZOS)

def voice_envelope(pcm_bytes, sr, fps):
    x = np.frombuffer(bytes(pcm_bytes), np.int16).astype(np.float32) / 32768
    n = int(len(x) / sr * fps) + 1; hop = sr / fps; a = np.zeros(n, np.float32)
    for i in range(n):
        seg = x[int(i * hop):int((i + 1) * hop)]
        if seg.size: a[i] = np.sqrt((seg ** 2).mean())
    ref = np.percentile(a[a > 0.005], 90) if (a > 0.005).any() else 1
    a = np.clip(a / ref, 0, 1.2)
    # syllable-ish flapping: open/close faster than the envelope alone
    return np.convolve(a, [0.25, 0.5, 0.25], "same")

# ------------------------------------------------------------------ captions
class ChunkCaptions:
    """2-3 words at a time, UPPERCASE, heavy font with a thick outline, key word in yellow."""
    def __init__(self, W, H, fg=(255, 255, 255), key=(255, 212, 0)):
        self.W, self.H = W, H; self.size = int(min(W, H) * (0.088 if H > W else 0.064))
        self.fg, self.key = fg, key; self.items, self.cache = [], {}

    def add(self, t0, groups, y):
        for gi, g in enumerate(groups):
            start = t0 + g[0][0]
            end = t0 + (groups[gi + 1][0][0] if gi + 1 < len(groups) else g[-1][1] + 0.3)
            self.items.append((start, end, [w[2] for w in g], y))

    def render(self, words):
        key = tuple(words)
        if key in self.cache: return self.cache[key]
        import dynamic, re
        f = mo.ff(None, self.size, BLACK_FONT); d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        clean = [re.sub(r"[.,;:!?¡¿\"“”]", "", w).upper() for w in words]
        clean = [c for c in clean if c] or [words[0].upper()]
        ki = dynamic.keyword_index(clean)
        while d.textlength(" ".join(clean), font=f) > self.W * 0.88 and f.size > 24: f = mo.ff(None, f.size * 0.9, BLACK_FONT)
        sw = max(3, f.size // 9); tw = int(d.textlength(" ".join(clean), font=f) + sw * 4); h = int(f.size * 1.6)
        im = Image.new("RGBA", (tw, h), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); x = sw * 2
        sh = Image.new("RGBA", (tw, h), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        for i, w in enumerate(clean):
            sd.text((x + sw * 0.6, h / 2 + sw * 1.2), w, font=f, fill=(0, 0, 0, 150), anchor="lm", stroke_width=sw, stroke_fill=(0, 0, 0, 150))
            dd.text((x, h / 2), w, font=f, fill=(self.key if i == ki else self.fg) + (255,), anchor="lm", stroke_width=sw, stroke_fill=INK + (255,))
            x += d.textlength(w + " ", font=f)
        sh = sh.filter(ImageFilter.GaussianBlur(sw * 0.6)); sh.alpha_composite(im)
        if len(self.cache) > 400: self.cache.clear()
        self.cache[key] = sh
        return sh

    def draw(self, frame, t):
        for s, e, words, y in self.items:
            if s <= t < e:
                im = self.render(words); k = (t - s) / 0.16
                if k < 1:
                    sc = 0.7 + 0.3 * mo.ease_out_back(k, 2.2); im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR)
                frame.alpha_composite(im, (int(self.W / 2 - im.width / 2), int(y - im.height / 2)))
                return

class NearBokeh:
    """Front layer: big soft out-of-focus dots drifting faster than everything else (parallax)."""
    def __init__(self, W, H, n=7, seed=8, color=(255, 205, 150)):
        rng = random.Random(seed); S = min(W, H); self.W, self.H = W, H; self.items = []
        for i in range(n):
            r = int(S * rng.uniform(0.03, 0.08)); im = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0))
            ImageDraw.Draw(im).ellipse([r, r, r * 3, r * 3], fill=color + (rng.randint(28, 60),))
            self.items.append((im.filter(ImageFilter.GaussianBlur(r * 0.45)), rng.uniform(0, W), rng.uniform(0, H), rng.uniform(8, 22) * S / 1000, i))

    def draw(self, frame, t, px=0.0):
        for im, x0, y0, sp, i in self.items:
            w = self.W + im.width
            x = (x0 + t * sp * 10 + px * self.W * 0.07) % w - im.width / 2
            y = y0 + math.sin(t * 0.5 + i) * self.H * 0.015
            frame.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))
