"""Camera, effects and transitions for the 'motion' look.

Each scene carries a list of events (absolute times), produced by its elements or the storyboard:
  {"t": 12.3, "zoom": 0.15, "focus": (x, y)}       push the camera in toward a point and hold
  {"t": 12.3, "shake": 18, "dur": 0.45}              screen shake (pixels), with a low "boom"
  {"t": 12.3, "flash": (255, 255, 255), "dur": 0.3}  full-frame flash
  {"t": 12.3, "burst": (x, y)}                       confetti / spark burst
Storyboard per scene: "camera": {"zoom": 0.1, "focus": [0.5, 0.4], "at": 0.3}, "shake_at": 0.5,
                      "transition": "zoom" | "whip" | "wipe" | "none"
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def ease(t):
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def ease_io(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- camera
def camera(events, start, dur, W, H, lt, default_focus=None):
    """(zoom, fx, fy) for scene-local time lt: slow push-in plus event zooms."""
    fx, fy = default_focus or (W / 2, H * 0.45)
    z = 1 + 0.045 * ease_io(lt / max(dur, 0.1))
    for e in events:
        if "zoom" in e:
            k = ease((start + lt - e["t"]) / e.get("dur", 0.6))
            if k > 0:
                z *= 1 + e["zoom"] * k
                ex, ey = e.get("focus", (fx, fy)); fx, fy = fx + (ex - fx) * k, fy + (ey - fy) * k
    return z, fx, fy

def zoom(img, z, fx, fy):
    if z <= 1.001: return img
    W, H = img.size; cw, ch = W / z, H / z
    x0 = min(max(0, fx - cw / 2), W - cw); y0 = min(max(0, fy - ch / 2), H - ch)
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))

# ---------------------------------------------------------------- shake / flash
def shake(events, t, fi):
    dx = dy = 0.0
    for e in events:
        if "shake" in e:
            k = (t - e["t"]) / e.get("dur", 0.45)
            if 0 <= k < 1:
                a = e["shake"] * (1 - k) ** 2
                dx += a * math.sin(fi * 2.7 + 1.3); dy += a * math.cos(fi * 3.9)
    return int(dx), int(dy)

def flash(frame, events, t):
    for e in events:
        if "flash" in e:
            k = (t - e["t"]) / e.get("dur", 0.3)
            if 0 <= k < 1:
                a = int(230 * (1 - k) ** 1.5)
                frame.paste(tuple(e["flash"]), (0, 0, frame.width, frame.height), Image.new("L", frame.size, a))

def offset(layer, dx, dy):
    if not dx and not dy: return layer
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0)); out.paste(layer, (dx, dy)); return out

# ---------------------------------------------------------------- bursts
COLORS = [(255, 196, 40), (255, 90, 90), (80, 170, 255), (110, 220, 120), (255, 255, 255), (200, 120, 255)]

class Bursts:
    def __init__(self, events, S):
        self.items = []
        for i, e in enumerate(events):
            if "burst" not in e: continue
            r = random.Random(i * 31 + int(e["t"] * 10)); x, y = e["burst"]; parts = []
            for _ in range(e.get("n", 26)):
                a = r.uniform(0, 2 * math.pi); v = r.uniform(0.35, 1.0) * S * 0.9
                parts.append((math.cos(a) * v, math.sin(a) * v - S * 0.25, r.choice(COLORS), r.uniform(0.006, 0.012) * S, r.uniform(0, 6.28)))
            self.items.append((e["t"], x, y, parts))
        self.S = S

    def draw(self, layer, t):
        if not self.items: return
        d = ImageDraw.Draw(layer)
        for t0, x, y, parts in self.items:
            s = t - t0
            if not 0 <= s < 0.9: continue
            al = int(255 * (1 - s / 0.9))
            for vx, vy, col, sz, ph in parts:
                px = x + vx * s; py = y + vy * s + 0.9 * self.S * s * s
                w = sz * (0.6 + 0.4 * abs(math.sin(ph + s * 12)))
                d.rectangle([px - w, py - sz, px + w, py + sz], fill=col + (al,))

# ---------------------------------------------------------------- transitions
def h_smear(img, f=10):
    W, H = img.size
    return img.resize((max(1, W // f), H), Image.BILINEAR).resize((W, H), Image.BILINEAR)

def transition(kind, prev, cur, k):
    """Blend the previous scene's last frame into the current frame; k = 0..1 progress."""
    if prev is None or k >= 1: return cur
    W, H = cur.size
    if kind == "whip":
        e = ease(k); out = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        out.paste(h_smear(prev, 14), (int(-W * e), 0)); out.paste(h_smear(cur, 14) if k < 0.6 else cur, (int(W * (1 - e)), 0))
        return out
    if kind == "wipe":
        r = math.hypot(W, H) / 2 * ease(k); m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], fill=255)
        out = prev.copy(); out.paste(cur, (0, 0), m)
        ImageDraw.Draw(out).ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], outline=(255, 196, 40, 255), width=max(4, W // 150))
        return out
    return cur

# ---------------------------------------------------------------- sounds
def boom(SR, dur=0.7):
    t = np.arange(int(SR * dur)) / SR
    f = 90 * np.exp(-t * 3) + 35
    ph = 2 * np.pi * np.cumsum(f) / SR
    rng = np.random.default_rng(3); noise = rng.standard_normal(t.size)
    k = int(SR * 0.002); noise = np.convolve(noise, np.ones(k) / k, mode="same")
    x = (np.sin(ph) * 0.8 + noise * 0.35) * np.exp(-t * 5)
    return (x / (np.abs(x).max() + 1e-9) * 0.45).astype(np.float32)

def sparkle(SR, dur=0.35):
    t = np.arange(int(SR * dur)) / SR; x = np.zeros_like(t)
    for i, fr in enumerate((1760, 2349, 2637, 3520)):
        s = t - i * 0.04; m = s >= 0
        x[m] += np.sin(2 * np.pi * fr * s[m]) * np.exp(-s[m] * 14)
    return (x / (np.abs(x).max() + 1e-9) * 0.18).astype(np.float32)

def saber(SR, dur=0.9):
    """Energy-blade ignition: a rising buzzy hum with a crackle, settling into a hum."""
    t = np.arange(int(SR * dur)) / SR
    f0 = 70 + 55 * (1 - np.exp(-t * 18)) + 3 * np.sin(2 * np.pi * 5 * t)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    x = np.sin(ph) * 0.6 + np.sin(2 * ph) * 0.35 + np.sign(np.sin(ph)) * 0.12 + np.sin(3.01 * ph) * 0.15
    rng = np.random.default_rng(9); crack = rng.standard_normal(t.size) * np.exp(-t * 25)
    sweep = np.sin(2 * np.pi * np.cumsum(600 + 1800 * np.exp(-t * 12)) / SR) * np.exp(-t * 10) * 0.4
    env = np.minimum(1, t / 0.03) * (0.55 + 0.45 * np.exp(-t * 6)) * np.minimum(1, (dur - t) / 0.25)
    y = (x + crack * 0.5 + sweep) * env
    return (y / (np.abs(y).max() + 1e-9) * 0.4).astype(np.float32)
