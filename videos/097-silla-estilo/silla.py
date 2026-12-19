"""5 s original short: 'Cuando por fin llegas a tu silla'. 2D character in a 3D low-poly room.
Style learned from reference: slow continuous push-in, punch-in + shake on impacts, overshoot pops,
squash & stretch, staggered icon tiles, radial rays, word captions with yellow active word, SFX on every action."""
import math, sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.expanduser("~/.claude/skills/youtube-studio/scripts"))
import story3d as S3, motion as mo
W, H, FPS, N = 1080, 1920, 30, 150
SS = 2; W2, H2 = W * SS, H * SS
OUT = sys.argv[1] if len(sys.argv) > 1 else "frames"
ONLY = [int(a) for a in sys.argv[2:]]
os.makedirs(OUT, exist_ok=True)
INK = (34, 28, 46)
def ease_out_back(k, s=1.9): k = min(1, max(0, k)); k -= 1; return 1 + k * k * ((s + 1) * k + s)
def smooth(k): k = min(1, max(0, k)); return k * k * (3 - 2 * k)
def eio(k): k = min(1, max(0, k)); return 4 * k ** 3 if k < .5 else 1 - (-2 * k + 2) ** 3 / 2
def eout(k): k = min(1, max(0, k)); return 1 - (1 - k) ** 3
def lerp(a, b, k): return a + (b - a) * k
def seg(f, a, b): return min(1, max(0, (f - a) / (b - a)))
def damp(f, at, amp, freq=0.55, dec=0.22):   # decaying oscillation after an impact
    if f < at: return 0.0
    x = f - at; return amp * math.exp(-x * dec) * math.cos(x * freq * 2)

box, cbox, cyl, sph = S3.box, S3.cbox, S3.cyl, S3.sphere
def rot_y(faces, ang, c):
    ca, sa = math.cos(ang), math.sin(ang); out = []
    for pts, col in faces:
        q = []
        for x, y, z in pts:
            dx, dz = x - c[0], z - c[2]; q.append((c[0] + dx * ca + dz * sa, y, c[2] - dx * sa + dz * ca))
        out.append((q, col))
    return out
def move(faces, d): return [([(x + d[0], y + d[1], z + d[2]) for x, y, z in pts], col) for pts, col in faces]

# ---------------------------------------------------------------- scene geometry
WALL_Z = 1.45
FLOOR = (196, 132, 84); FLOOR2 = (178, 116, 72)
def room_far():   # wall + things on it (rendered to a soft, slightly blurred layer)
    F = []
    F += box((-4, 0, WALL_Z), (8, 4.2, 0.1), (247, 214, 170))          # wall
    F += box((-4, 0, WALL_Z - 0.01), (8, 0.85, 0.04), (58, 140, 150))   # wainscot
    F += box((-4, 0.85, WALL_Z - 0.03), (8, 0.05, 0.05), (245, 236, 220))
    F += box((-4, 0, WALL_Z - 0.02), (8, 0.12, 0.04), (226, 200, 170))  # skirting
    # window with sky
    F += cbox((-1.25, 1.05, WALL_Z - 0.03), (0.95, 1.05, 0.04), (250, 246, 236))
    F += cbox((-1.25, 1.12, WALL_Z - 0.05), (0.8, 0.91, 0.03), (150, 205, 245))
    F += cbox((-1.25, 1.12, WALL_Z - 0.07), (0.04, 0.91, 0.02), (250, 246, 236))
    F += cbox((-1.25, 1.55, WALL_Z - 0.07), (0.8, 0.04, 0.02), (250, 246, 236))
    # shelf with books
    F += cbox((1.05, 1.62, WALL_Z - 0.16), (1.0, 0.05, 0.3), (60, 150, 150))
    x = 0.62; cols = [(232, 87, 77), (70, 120, 200), (250, 196, 60), (60, 150, 120), (150, 90, 180), (240, 140, 60)]
    for i, h in enumerate([0.26, 0.22, 0.3, 0.2, 0.27, 0.24]):
        F += cbox((x, 1.67, WALL_Z - 0.16), (0.07, h, 0.22), cols[i]); x += 0.09
    F += sph((1.34, 1.78, WALL_Z - 0.16), 0.1, (90, 170, 90))
    F += cbox((1.34, 1.67, WALL_Z - 0.16), (0.14, 0.08, 0.14), (210, 120, 80))
    # poster
    F += cbox((0.15, 1.45, WALL_Z - 0.03), (0.55, 0.72, 0.02), (250, 196, 60))
    F += cbox((0.15, 1.62, WALL_Z - 0.05), (0.3, 0.3, 0.02), (232, 87, 77))
    F += cbox((0.15, 1.52, WALL_Z - 0.06), (0.4, 0.06, 0.02), (60, 150, 150))
    return F
LIGHTS = [(-2.2 + i * 0.36, 2.18 - 0.07 * math.sin(i * 0.9) ** 2, WALL_Z - 0.06) for i in range(13)]

def desk(jolt):
    F = []
    dz = 0.95; y0 = jolt
    F += cbox((0.55, 0.72 + y0, dz), (1.7, 0.07, 0.75), (186, 124, 78))
    for x in (-0.22, 1.32):
        F += cbox((x, 0, dz), (0.06, 0.72, 0.68), (60, 50, 66))
    F += cbox((0.55, 0.3, dz + 0.3), (1.5, 0.04, 0.04), (60, 50, 66))
    return F
def desk_items(jolt, mug_hop, lamp_on, screen_on):
    F = []; dz = 0.95; y = 0.79 + jolt
    # monitor
    F += cbox((0.8, y, dz + 0.12), (0.22, 0.03, 0.16), (50, 44, 60))
    F += cbox((0.8, y, dz + 0.15), (0.05, 0.22, 0.04), (50, 44, 60))
    F += cbox((0.8, y + 0.2, dz + 0.12), (0.8, 0.46, 0.05), (40, 36, 52))
    scr = tuple(int(lerp(a, b, screen_on)) for a, b in zip((30, 34, 50), (120, 200, 255)))
    F += cbox((0.8, y + 0.23, dz + 0.09), (0.74, 0.4, 0.01), scr)
    # keyboard
    F += cbox((0.8, y, dz - 0.18), (0.55, 0.025, 0.16), (235, 235, 240))
    # mug
    F += cyl((0.05, y + mug_hop, dz - 0.15), 0.06, 0.12, (232, 87, 77), n=10)
    # lamp
    F += cyl((1.25, y, dz + 0.05), 0.09, 0.03, (60, 150, 150), n=10)
    F += cyl((1.25, y + 0.03, dz + 0.05), 0.015, 0.36, (60, 150, 150), n=6)
    shade = tuple(int(lerp(a, b, lamp_on)) for a, b in zip((60, 150, 150), (255, 226, 140)))
    F += cyl((1.25, y + 0.33, dz + 0.0), 0.15, 0.13, shade, n=12, r2=0.06)
    # plant on floor
    F += cyl((-1.45, 0, 0.9), 0.17, 0.32, (210, 120, 80), n=10, r2=0.2)
    for k in range(7):
        a = k * 0.9; F += S3.blob((-1.45 + 0.13 * math.cos(a), 0.45 + 0.07 * (k % 3), 0.9 + 0.1 * math.sin(a)), 0.15, (70 + 10 * (k % 3), 160, 90), seed=k)
    return F

RED = (238, 86, 74); RED2 = (205, 66, 58); DARK = (52, 46, 62); MET = (150, 150, 165)
def chair(yaw, pos, squish=0.0, tilt=0.0):
    F = []
    for i in range(5):                       # star base
        a = i * 2 * math.pi / 5 + 0.3
        leg = cbox((0.2, 0.06, 0), (0.4, 0.05, 0.06), DARK)
        F += rot_y(leg, a, (0, 0, 0))
        F += rot_y(sph((0.4, 0.045, 0), 0.045, (30, 28, 36), n=8, m=4), a, (0, 0, 0))
    F += cyl((0, 0.08, 0), 0.05, 0.2, DARK, n=8)
    F += cyl((0, 0.28, 0), 0.03, 0.14 - squish * 0.6, MET, n=8)
    sy = 0.42 - squish
    F += cbox((0, sy, 0), (0.62, 0.11, 0.58), RED)                     # seat
    F += cbox((0, sy + 0.11, 0), (0.56, 0.02, 0.52), RED2)
    F += cbox((0, sy + 0.05, 0.27), (0.08, 0.3, 0.06), DARK)           # back stem
    F += cbox((0, sy + 0.25, 0.31), (0.6, 0.5, 0.1), RED)             # backrest
    F += cbox((0, sy + 0.32, 0.27), (0.46, 0.3, 0.02), RED2)
    for sx in (-0.33, 0.33):                                            # armrests
        F += cbox((sx, sy + 0.08, 0.05), (0.04, 0.2, 0.04), DARK)
        F += cbox((sx, sy + 0.27, -0.02), (0.08, 0.04, 0.34), DARK)
    if tilt: F = [([(x, y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)) for x, y, z in p], c) for p, c in F]
    F = rot_y(F, yaw, (0, 0, 0))
    return move(F, pos)

# ---------------------------------------------------------------- 2D character (own design)
SKIN = (255, 206, 160); HOOD = (46, 178, 142); HOOD2 = (32, 146, 116); HAIR = (236, 112, 52); PANTS = (62, 62, 92)
def character(s, pose, ph, sx=1.0, sy=1.0, back=False, arms="down", blink=False):
    """s = head radius px (canvas 8s x 9s, anchor = hips at (4s, 6s))."""
    Wc, Hc = int(8 * s), int(9 * s); im = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ow = max(3, int(s * 0.11)); cx, hip = 4 * s, 6 * s
    bw, bh = 0.95 * s * sx, 2.15 * s * sy      # bean body
    top = hip - bh
    def limb(p0, p1, p2, w, col):   # stick limbs (reference style): thin ink lines
        w = max(3, s * 0.13)
        d.line([p0, p1, p2], fill=INK, width=int(w), joint="curve")
        for p in (p0, p1, p2): d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=INK)
    lw = s * 0.28
    # legs
    for sg in (-1, 1):
        hx = cx + sg * bw * 0.45
        if pose == "sit":
            k1 = (hx + sg * s * 0.15, hip + s * 0.35); f1 = (hx + sg * s * 0.25, hip + s * 1.3)
        elif pose == "run":
            a = math.sin(ph + (0 if sg < 0 else math.pi)) * 0.7
            k1 = (hx + math.sin(a) * s * 0.7, hip + math.cos(a) * s * 0.75); f1 = (k1[0] + math.sin(a - 0.5) * s * 0.75, k1[1] + s * 0.75)
        elif pose == "jump":
            k1 = (hx + sg * s * 0.35, hip + s * 0.55); f1 = (hx + sg * s * 0.2, hip + s * 1.2)
        elif pose == "crouch":
            k1 = (hx + sg * s * 0.55, hip + s * 0.45); f1 = (hx + sg * s * 0.3, hip + s * 0.9)
        else:
            k1 = (hx, hip + s * 0.75); f1 = (hx, hip + s * 1.5)
        limb((hx, hip - s * 0.1), k1, f1, lw, PANTS)
        d.ellipse([f1[0] - s * 0.16, f1[1] - s * 0.06, f1[0] + s * 0.16, f1[1] + s * 0.1], fill=INK)
    # arms (behind body when down)
    def arm(sg):
        sh = (cx + sg * bw * 0.8, top + bh * 0.3)
        if arms == "up": el = (sh[0] + sg * s * 0.5, sh[1] - s * 0.7); hd = (sh[0] + sg * s * 0.35, sh[1] - s * 1.55)
        elif arms == "wave" and sg > 0:
            w = math.sin(ph * 1.0) * 0.4; el = (sh[0] + s * 0.6, sh[1] - s * 0.4); hd = (el[0] + math.sin(w) * s * 0.7, el[1] - math.cos(w) * s * 0.7)
        elif arms == "side": el = (sh[0] + sg * s * 0.7, sh[1] + s * 0.2); hd = (sh[0] + sg * s * 1.25, sh[1] - s * 0.15)
        elif arms == "back": el = (sh[0] + sg * s * 0.55, sh[1] + s * 0.4); hd = (sh[0] + sg * s * 1.0, sh[1] + s * 0.95)
        else: el = (sh[0] + sg * s * 0.25, sh[1] + s * 0.65); hd = (sh[0] + sg * s * 0.3, sh[1] + s * 1.3)
        limb(sh, el, hd, s * 0.24, HOOD2)
        d.ellipse([hd[0] - s * 0.11, hd[1] - s * 0.11, hd[0] + s * 0.11, hd[1] + s * 0.11], fill=INK)
    for sg in (-1, 1): arm(sg)
    # body
    d.rounded_rectangle([cx - bw, top, cx + bw, hip + s * 0.15], radius=bw * 0.95, fill=HOOD, outline=INK, width=ow)
    if not back:
        d.rounded_rectangle([cx - bw * 0.55, top + bh * 0.52, cx + bw * 0.55, top + bh * 0.75], radius=s * 0.15, fill=HOOD2)   # pocket
        for sg in (-1, 1): d.line([cx + sg * s * 0.18, top + s * 0.15, cx + sg * s * 0.2, top + s * 0.85], fill=(250, 250, 250), width=max(2, int(s * 0.06)))
    else:
        d.arc([cx - bw * 0.8, top - s * 0.1, cx + bw * 0.8, top + bh * 0.45], 20, 160, fill=HOOD2, width=int(s * 0.12))
    # head
    hr = s * 1.15; hy = top - hr * 0.6
    d.ellipse([cx - hr, hy - hr, cx + hr, hy + hr], fill=SKIN, outline=INK, width=ow)
    # hair: spiky orange tuft
    pts = []; n = 9
    for i in range(n + 1):
        a = math.pi + i * math.pi / n; r = hr * (1.12 if i % 2 else 0.98)
        pts.append((cx + math.cos(a) * r, hy + math.sin(a) * r - hr * 0.08))
    if back:
        d.ellipse([cx - hr * 1.02, hy - hr * 1.02, cx + hr * 1.02, hy + hr * 0.85], fill=HAIR, outline=INK, width=ow)
    else:
        d.polygon(pts + [(cx + hr * 0.95, hy - hr * 0.05), (cx + hr * 0.3, hy - hr * 0.35), (cx - hr * 0.2, hy - hr * 0.15), (cx - hr * 0.95, hy - hr * 0.05)], fill=HAIR, outline=INK)
        d.line(pts, fill=INK, width=ow)
        ey = hy + hr * 0.12
        for sg in (-1, 1):
            ex = cx + sg * hr * 0.36
            if blink: d.arc([ex - hr * 0.14, ey - hr * 0.1, ex + hr * 0.14, ey + hr * 0.12], 200, 340, fill=INK, width=ow)
            else:
                d.ellipse([ex - hr * 0.12, ey - hr * 0.16, ex + hr * 0.12, ey + hr * 0.16], fill=INK)
                d.ellipse([ex - hr * 0.02, ey - hr * 0.11, ex + hr * 0.06, ey - hr * 0.03], fill=(255, 255, 255))
            d.line([ex - hr * 0.15, ey - hr * 0.3 + (hr * 0.04 if sg < 0 else 0), ex + hr * 0.15, ey - hr * 0.3 - (0 if sg < 0 else hr * 0.04)], fill=INK, width=int(hr * 0.1))
            d.ellipse([ex + sg * hr * 0.1 - hr * 0.13, ey + hr * 0.25, ex + sg * hr * 0.1 + hr * 0.13, ey + hr * 0.37], fill=(255, 150, 140))
        d.chord([cx - hr * 0.3, ey + hr * 0.12, cx + hr * 0.3, ey + hr * 0.58], 0, 180, fill=(120, 40, 50), outline=INK, width=ow)
        d.chord([cx - hr * 0.16, ey + hr * 0.38, cx + hr * 0.16, ey + hr * 0.58], 0, 180, fill=(240, 110, 110))
    return im

# ---------------------------------------------------------------- UI bits
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
_fc = {}
def font(px):
    px = int(px)
    if px not in _fc: _fc[px] = ImageFont.truetype(FONT, px)
    return _fc[px]
def tile(ch, size, badge=0.0):
    im = Image.new("RGBA", (int(size * 1.35), int(size * 1.35)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    o = size * 0.12; r = size * 0.24
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([o + size * 0.04, o + size * 0.1, o + size + size * 0.04, o + size + size * 0.1], r, fill=(30, 20, 40, 110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(size * 0.05)))
    d.rounded_rectangle([o, o, o + size, o + size], r, fill=(255, 250, 242), outline=INK, width=max(3, int(size * 0.045)))
    e = mo.emoji_img(ch, int(size * 0.62) // 4 * 4).convert("RGBA")
    im.alpha_composite(e, (int(o + size / 2 - e.width / 2), int(o + size / 2 - e.height / 2)))
    if badge > 0.01:
        br = size * 0.2 * ease_out_back(badge); bx, by = o + size - size * 0.05, o + size * 0.05
        d.ellipse([bx - br, by - br, bx + br, by + br], fill=(60, 200, 110), outline=INK, width=max(2, int(size * 0.035)))
        if badge > 0.5: d.line([(bx - br * 0.45, by), (bx - br * 0.1, by + br * 0.4), (bx + br * 0.5, by - br * 0.4)], fill=(255, 255, 255), width=max(2, int(br * 0.3)), joint="curve")
    return im
def sparkle(d, x, y, r, col=(255, 222, 90)):
    pts = []
    for i in range(8):
        a = i * math.pi / 4; rr = r if i % 2 == 0 else r * 0.28
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    d.polygon(pts, fill=col, outline=INK)

CAPS = [(0, 34, ["CUANDO", "POR", "FIN"], [0, 11, 19]), (34, 150, ["LLEGAS", "A", "TU", "SILLA"], [34, 58, 68, 82])]
def caption(img, f):
    for a, b, words, starts in CAPS:
        if not (a <= f < b): continue
        d = ImageDraw.Draw(img); fs = 96; fo = font(fs)
        k = ease_out_back(seg(f, a - (6 if a == 0 else 0), a + (0 if a == 0 else 6))); fo = font(max(8, fs * (0.6 + 0.4 * k)))
        widths = [d.textlength(w, font=fo) for w in words]; gap = fo.size * 0.28
        tot = sum(widths) + gap * (len(words) - 1); x = W / 2 - tot / 2; y = H * 0.82
        act = max(i for i, s in enumerate(starts) if f >= s)
        for i, w in enumerate(words):
            pk = 1 + 0.08 * max(0, 1 - (f - starts[i]) / 5) if i == act else 1
            fw = font(fo.size * pk) if pk != 1 else fo
            yy = y - (fw.size - fo.size) * 0.5
            d.text((x - (d.textlength(w, font=fw) - widths[i]) / 2, yy), w, font=fw, fill=(255, 214, 10) if i == act else (255, 255, 255), stroke_width=11, stroke_fill=(28, 22, 36))
            x += widths[i] + gap

# ---------------------------------------------------------------- timeline
def state(f):
    st = {}
    # camera: continuous slow push, dolly with the chair roll, punch-ins on impacts
    roll = eio(seg(f, 104, 122))
    st["chair_z"] = lerp(-0.45, 0.1, roll)
    push = f / N
    st["cam"] = (0.04, lerp(1.5, 1.42, push), lerp(-2.95, -2.6, push) + roll * 0.42)
    st["look"] = (0.1, 0.72, lerp(0.4, 0.6, push) + roll * 0.42)
    st["punch"] = 1 + max(0, damp(f, 34, 0.06, 0.0, 0.25)) + max(0, damp(f, 122, 0.045, 0.0, 0.3)) + 0.03 * ease_out_back(seg(f, 74, 80)) * (1 - seg(f, 80, 100))
    st["shake"] = (damp(f, 34, 10, 0.9, 0.3) + damp(f, 122, 12, 1.1, 0.3), damp(f, 34, 6, 1.3, 0.3) + damp(f, 122, 8, 1.4, 0.3))
    # chair spin 38..74 (one full turn), settle wobble
    spin = eio(seg(f, 38, 74)) * 2 * math.pi
    st["yaw"] = spin + math.radians(damp(f, 74, 9, 0.5, 0.18)) + 0.06 * math.sin(f * 0.15) * (1 - seg(f, 8, 30))
    st["squish"] = max(0, damp(f, 34, 0.06, 0.6, 0.25)) + max(0, damp(f, 122, 0.03, 0.6, 0.3))
    st["jolt"] = max(0, damp(f, 122, 0.012, 0.9, 0.3)); st["mug"] = max(0, 0.05 * math.sin(seg(f, 122, 130) * math.pi))
    st["lamp"] = seg(f, 126, 128); st["screen"] = smooth(seg(f, 126, 132))
    if 42 <= f < 74:   # cut: low-angle close-up of the spin, slow push
        k = seg(f, 42, 74)
        st["cam"] = (lerp(0.75, 0.55, k), 0.32, st["chair_z"] - lerp(1.75, 1.5, k)); st["look"] = (0.0, 0.95, st["chair_z"])
        st["punch"] = 1.0 + 0.04 * (1 - eout(seg(f, 42, 47)))
    st["rays"] = ease_out_back(seg(f, 74, 84)) * (1 - 0.6 * seg(f, 104, 120))
    return st

def char_state(f, st):
    """returns (world anchor, pose, ph, sx, sy, back, arms, blink)"""
    cz = st["chair_z"]
    if f < 8: return None
    if f < 16:   # run in from the left
        k = eout(seg(f, 8, 16)); x = lerp(-1.5, -0.66, k)
        return (x, 0.0, cz + 0.3), "run", f * 1.3, 1.0 + 0.12 * (1 - k), 1.0 - 0.06 * (1 - k), False, "back", False
    if f < 24:   # land, squash, anticipation crouch
        sq = damp(f, 16, 0.18, 0.6, 0.3); cr = smooth(seg(f, 19, 24))
        return (-0.66, 0.0, cz + 0.3), "crouch" if cr > 0.4 else "stand", 0, 1 + sq * 0.6 + cr * 0.12, 1 - sq - cr * 0.16, False, "side", False
    seat = 0.53 - st["squish"]
    if f < 34:   # jump arc onto the seat
        k = seg(f, 24, 34); x = lerp(-0.66, 0.0, eio(k)); y = lerp(0.0, seat, k) + math.sin(k * math.pi) * 0.55
        z = lerp(cz + 0.3, cz + 0.02, k)
        st_ = 1 + 0.18 * math.sin(k * math.pi)
        return (x, y, z), "jump", 0, 1 / st_, st_, False, "up", False
    yaw = st["yaw"] % (2 * math.pi)
    back = math.pi * 0.5 < yaw < math.pi * 1.5
    sq = max(0, damp(f, 34, 0.2, 0.6, 0.28)) + max(0, damp(f, 122, 0.1, 0.6, 0.3))
    arms = "up" if (38 <= f < 76 or f >= 128) else ("wave" if 80 <= f < 104 else "side")
    r = 0.02; off = (math.sin(st["yaw"]) * r, 0, math.cos(st["yaw"]) * r)
    return (off[0], seat, cz + 0.02 + off[2]), "sit", f * 0.55, 1 + sq * 0.5, 1 - sq, back, arms, (f % 47) in (0, 1, 2) and not back

ICONS = [("🎧", 80), ("🎮", 88), ("☕", 96)]
SPARK = [(-0.30, 0.25, 130), (0.27, 0.18, 132), (-0.2, 0.08, 135), (0.33, 0.33, 137)]

def render(f):
    st = state(f)
    cam = S3.Cam(st["cam"], st["look"], 3300 * SS / 2 * 2 / 2 * 1.0, W2, H2)
    sun = S3._norm((-0.55, 0.85, -0.55)); amb = 0.64
    def shade(col, n, glow=False):
        if glow: return col
        lam = amb + (1 - amb) * max(0.0, float(np.dot(n, sun))) * 1.1
        return tuple(int(min(255, c * lam)) for c in col)
    def faces_to_items(F, items, glow_cols=(), bias=0.0):
        for pts, col in F:
            P = [cam.proj(q) for q in pts]
            if any(p is None for p in P): continue
            c = np.mean(pts, 0)
            n = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0])); nn = np.linalg.norm(n)
            if nn < 1e-12: continue
            n /= nn
            if np.dot(n, c - cam.p) > 0: n = -n
            cc = shade(col, n, col in glow_cols)
            items.append((float(np.linalg.norm(c - cam.p)) + bias, "p", ([(p[0], p[1]) for p in P], cc)))
    # --- background layer: wall + floor
    bg = Image.new("RGBA", (W2, H2), (240, 222, 196, 255)); d = ImageDraw.Draw(bg)
    # floor planks
    for i in range(-14, 15):
        x0 = i * 0.32
        q = [cam.proj((x0, 0, -6)), cam.proj((x0 + 0.32, 0, -6)), cam.proj((x0 + 0.32, 0, WALL_Z)), cam.proj((x0, 0, WALL_Z))]
        if any(p is None for p in q): continue
        d.polygon([(p[0], p[1]) for p in q], fill=FLOOR if i % 2 else FLOOR2, outline=(120, 70, 45), width=3)
    # rug
    rug = [cam.proj((math.cos(a) * 1.1, 0.001, -0.15 + math.sin(a) * 0.75)) for a in np.linspace(0, 2 * math.pi, 40)]
    if all(rug): d.polygon([(p[0], p[1]) for p in rug], fill=(60, 150, 150), outline=INK, width=6)
    rug2 = [cam.proj((math.cos(a) * 0.85, 0.002, -0.15 + math.sin(a) * 0.55)) for a in np.linspace(0, 2 * math.pi, 40)]
    if all(rug2): d.line([(p[0], p[1]) for p in rug2] + [(rug2[0][0], rug2[0][1])], fill=(245, 230, 200), width=int(10 * SS))
    far = []; faces_to_items(room_far(), far)
    wall = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); dw = ImageDraw.Draw(wall)
    for _, _, (pts, cc) in sorted(far, key=lambda q: -q[0]): dw.polygon(pts, fill=cc, outline=INK, width=4)
    # rays burst behind the chair (on the wall)
    if st["rays"] > 0.01:
        rl = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); dr = ImageDraw.Draw(rl)
        cpt = cam.proj((0, 0.95, WALL_Z - 0.1)); R = 1900 * st["rays"]
        for i in range(16):
            a0 = i * 2 * math.pi / 16 + f * 0.02; a1 = a0 + math.pi / 16
            dr.polygon([(cpt[0], cpt[1]), (cpt[0] + math.cos(a0) * R, cpt[1] + math.sin(a0) * R), (cpt[0] + math.cos(a1) * R, cpt[1] + math.sin(a1) * R)], fill=(255, 190, 80, int(130 * min(1, st["rays"]))))
        wall.alpha_composite(rl)
    # string lights
    for i, p in enumerate(LIGHTS):
        P = cam.proj(p)
        if P:
            r = 10 * SS * 4.0 / P[2] * 2; on = 0.75 + 0.25 * math.sin(f * 0.2 + i)
            dw.ellipse([P[0] - r * 2.2, P[1] - r * 2.2, P[0] + r * 2.2, P[1] + r * 2.2], fill=(255, 220, 140, int(60 * on)))
            dw.ellipse([P[0] - r, P[1] - r, P[0] + r, P[1] + r], fill=(255, 236, 170), outline=(200, 150, 80))
    wy = cam.proj((0, 0, WALL_Z))[1]
    mask = Image.new("L", (W2, H2), 0); ImageDraw.Draw(mask).rectangle([0, 0, W2, wy], fill=255)
    wall_full = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); wall_full.paste(wall, (0, 0), wall)
    bg.alpha_composite(wall_full.filter(ImageFilter.GaussianBlur(3.2 * SS)))
    d = ImageDraw.Draw(bg)
    # contact shadows
    shl = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); ds = ImageDraw.Draw(shl)
    def blob_sh(x, z, rx, rz, a):
        pts = [cam.proj((x + math.cos(t) * rx, 0.003, z + math.sin(t) * rz)) for t in np.linspace(0, 2 * math.pi, 24)]
        if all(pts): ds.polygon([(p[0], p[1]) for p in pts], fill=(40, 20, 20, a))
    blob_sh(0, st["chair_z"], 0.5, 0.45, 110); blob_sh(0.55, 0.95, 1.0, 0.5, 90); blob_sh(-1.45, 0.9, 0.3, 0.25, 90)
    cs = char_state(f, st)
    if cs and cs[1] != "sit": blob_sh(cs[0][0], cs[0][2], 0.28 * (1 - min(0.6, cs[0][1])), 0.14 * (1 - min(0.6, cs[0][1])), int(110 * (1 - min(0.7, cs[0][1]))))
    bg.alpha_composite(shl.filter(ImageFilter.GaussianBlur(14 * SS)))
    # --- foreground: desk, items, chair, character (painter sorted)
    items = []
    faces_to_items(desk(st["jolt"]) + desk_items(st["jolt"], st["mug"], st["lamp"], st["screen"]), items,
                   glow_cols=tuple(c for _, c in desk_items(0, 0, 1, 1) if c[0] > 250 and c[1] > 220) if st["lamp"] > 0.5 else ())
    faces_to_items(chair(st["yaw"], (0, 0, st["chair_z"]), st["squish"]), items)
    if cs:
        (x, y, z), pose, ph, sx, sy, back, arms, blink = cs
        P = cam.proj((x, y, z))
        s = 0.17 * cam.f / P[2]
        spr = character(s, pose, ph, sx, sy, back, arms, blink)
        depth = float(np.linalg.norm(np.array((x, y + 0.3, z)) - cam.p))
        if pose == "sit":
            cc_ = float(np.linalg.norm(np.array((0, 0.5, st["chair_z"])) - cam.p))
            depth = cc_ - 0.12 if back else cc_ - 0.6
        items.append((depth, "s", (spr, P[0] - 4 * s, P[1] - 6 * s)))
    for dist, kind, data in sorted(items, key=lambda q: -q[0]):
        if kind == "p":
            pts, cc = data; d.polygon(pts, fill=cc, outline=INK, width=5)
        else:
            spr, x, y = data; bg.alpha_composite(spr, (int(x), int(y))); d = ImageDraw.Draw(bg)
    # lamp glow
    if st["lamp"] > 0:
        gl = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); dg = ImageDraw.Draw(gl)
        P = cam.proj((1.25, 0.95 + st["jolt"], 0.95)); r = 420 * SS * st["lamp"] / 2
        dg.ellipse([P[0] - r, P[1] - r * 0.6, P[0] + r, P[1] + r * 1.2], fill=(255, 210, 120, 70))
        bg.alpha_composite(gl.filter(ImageFilter.GaussianBlur(60 * SS / 2)))
    if st["screen"] > 0:
        gl = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); dg = ImageDraw.Draw(gl)
        P = cam.proj((0.8, 1.0, 0.95)); r = 380 * SS / 2
        dg.ellipse([P[0] - r * 1.4, P[1] - r, P[0] + r * 1.4, P[1] + r], fill=(120, 200, 255, int(55 * st["screen"])))
        bg.alpha_composite(gl.filter(ImageFilter.GaussianBlur(70 * SS / 2)))
    img = bg.resize((W, H), Image.LANCZOS)
    # --- camera punch + shake (post)
    z = st["punch"]; sx_, sy_ = st["shake"]
    if z != 1 or sx_ or sy_:
        cw, ch = W / z, H / z; x0 = (W - cw) / 2 - sx_ / z; y0 = (H - ch) / 2 - sy_ / z
        img = img.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BICUBIC)
    d = ImageDraw.Draw(img, "RGBA")
    # speed arcs while spinning
    if 42 <= f < 72:
        P = cam.proj((0, 0.5, st["chair_z"])); cx_, cy_ = P[0] / SS, P[1] / SS
        k = math.sin(seg(f, 42, 72) * math.pi)
        for i in range(3):
            r = 330 + i * 50; a = (f * 40 + i * 120) % 360
            d.arc([cx_ - r, cy_ - r * 0.3, cx_ + r, cy_ + r * 0.3], a, a + 60, fill=(255, 255, 255, int(210 * k)), width=9)
    # icon tiles (staggered pops, row above the head)
    if cs:
        P = cam.proj((0, 1.45, st["chair_z"])); hx_, hy_ = P[0] / SS, P[1] / SS - 120
        for i, (ch_, at) in enumerate(ICONS):
            k = seg(f, at, at + 7)
            if k <= 0: continue
            sc = ease_out_back(k, 2.4) * (1 - 0.25 * seg(f, 104, 116)); size = 170 * sc
            if size < 6: continue
            bob = math.sin((f - at) * 0.18 + i) * 6
            t_ = tile(ch_, size, seg(f, 134, 140) if i == 2 else 0)
            x = W / 2 + (i - 1) * 230 - t_.width / 2; y = H * 0.17 + bob - t_.height / 2 - (1 - min(1, k * 1.4)) * 60
            img.alpha_composite(t_, (int(x), int(y)))
        d = ImageDraw.Draw(img, "RGBA")
        for x, y, at in SPARK:
            k = seg(f, at, at + 6)
            if 0 < k:
                P = cam.proj((x, 1.0 + y, st["chair_z"])); r = 34 * ease_out_back(k, 2.5) * (1 - 0.5 * seg(f, at + 10, at + 20))
                sparkle(d, P[0] / SS, P[1] / SS, r)
    # warm grade + vignette
    caption(img, f)
    return img

vig = None
def finish(img):
    global vig
    if vig is None:
        yy, xx = np.mgrid[0:H, 0:W]; r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.7)) ** 2)
        vig = Image.fromarray((np.clip((r - 0.55) * 160, 0, 90)).astype(np.uint8), "L")
    dark = Image.new("RGBA", (W, H), (40, 20, 30, 255)); img.paste(dark, (0, 0), vig)
    return img.convert("RGB")

for f in (ONLY or range(N)):
    finish(render(f)).save(f"{OUT}/{f:04d}.png")
    if f % 25 == 0: print("frame", f, flush=True)
