#!/usr/bin/env python3
"""Dynamic ("energetic") renderer for make_video.py storyboards.

Frame-by-frame animation in the style of high-retention Shorts/TikToks:
  - word-by-word captions (2-3 words, key word in the accent colour), timed to the voice
  - elements pop in with a bounce (kicker, icons, big numbers that count up, scale circles)
  - punch-zoom transition + whoosh on every scene change, slow background drift
  - progress bar, pop/whoosh sound effects, optional generated ambient music
  - frame-exact audio: one continuous voice track, mixed and loudness-normalised

Used by `make_video.py render` (style "edit": "dynamic", the default).
Extra per-scene keys:  "icons": ["☀️", "✈️"]   emoji tiles that pop in
Extra top-level keys:  "music": "ambient" | "none" | path,  "sfx": true|false,
                       "captions": true|false, "progress": true|false
"""
import difflib, json, math, os, re, subprocess, sys, tempfile, unicodedata
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import make_video as mv

EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
FPS, SR = mv.FPS, mv.SR

# ---------------------------------------------------------------- easing
def ease_out_back(t, s=1.70158):
    t = min(1.0, max(0.0, t)) - 1
    return t * t * ((s + 1) * t + s) + 1

def ease_out_cubic(t):
    t = min(1.0, max(0.0, t)); return 1 - (1 - t) ** 3

# ---------------------------------------------------------------- sprites
class Sprite:
    """An RGBA image placed by its centre, with an entrance animation."""
    def __init__(self, img, cx, cy, start, anim="pop", dur=0.35):
        self.img, self.cx, self.cy, self.start, self.anim, self.dur = img, cx, cy, start, anim, dur

    def draw(self, frame, t):
        k = (t - self.start) / self.dur
        if k < 0: return
        img = self.img
        if k < 1:
            if self.anim == "pop":
                s = max(0.01, ease_out_back(k))
                img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.BILINEAR)
            elif self.anim == "slide":
                e = ease_out_cubic(k)
                img = img.copy(); img.putalpha(img.getchannel("A").point(lambda a: int(a * e)))
                frame.alpha_composite(img, (int(self.cx - img.width / 2), int(self.cy - img.height / 2 - (1 - e) * 40)))
                return
            elif self.anim == "fade":
                img = img.copy(); img.putalpha(img.getchannel("A").point(lambda a: int(a * ease_out_cubic(k))))
        frame.alpha_composite(img, (int(self.cx - img.width / 2), int(self.cy - img.height / 2)))

def to_sprite(draw_fn, W, H, start, anim="pop", dur=0.35):
    """Run a make_video draw function on a transparent canvas and cut it out."""
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_fn(canvas)
    box = canvas.getchannel("A").getbbox()
    if not box: return None
    pad = 6; box = (max(0, box[0] - pad), max(0, box[1] - pad), min(W, box[2] + pad), min(H, box[3] + pad))
    return Sprite(canvas.crop(box), (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, start, anim, dur)

def emoji_tile(ch, size):
    tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle([4, 8, size - 4, size - 2], radius=size // 4, fill=(0, 0, 0, 90))          # shadow
    d.rounded_rectangle([4, 2, size - 4, size - 8], radius=size // 4, fill=(255, 255, 255, 255), outline=(30, 30, 30, 255), width=max(3, size // 30))
    try:
        ef = ImageFont.truetype(EMOJI_FONT, 109)
        g = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((80, 80), ch, font=ef, embedded_color=True, anchor="mm")
        gb = g.getbbox(); g = g.crop(gb) if gb else g
        gs = int(size * 0.6); g = g.resize((gs, int(gs * g.height / max(1, g.width))), Image.LANCZOS)
        tile.alpha_composite(g, ((size - g.width) // 2, (size - 6 - g.height) // 2))
    except OSError:
        f = mv.font(None, int(size * 0.5)); d.text((size / 2, size / 2 - 3), ch, font=f, fill=(20, 20, 20), anchor="mm")
    return tile

# ---------------------------------------------------------------- count-up numbers
NUM = re.compile(r"\d{1,3}(?:\.\d{3})+|\d+(?:,\d+)?")

def count_text(value, k):
    """Return value with its first number scaled by k (0..1), keeping Spanish formatting."""
    m = NUM.search(value)
    if not m or k >= 1: return value
    s = m.group(); dec = s.split(",")[1] if "," in s else ""
    target = float(s.replace(".", "").replace(",", "."))
    cur = target * ease_out_cubic(k)
    if dec: txt = f"{cur:.{len(dec)}f}".replace(".", ",")
    else:
        txt = f"{int(round(cur)):,}".replace(",", ".") if "." in s else str(int(round(cur)))
    return value[:m.start()] + txt + value[m.end():]

class StatSprite:
    def __init__(self, value, label, W, H, fg, accent, fontpath, start):
        self.value, self.start, self.W, self.H, self.accent = value, start, W, H, accent
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        self.f, lines, self.size = mv.fit(d, value, fontpath, int(min(W, H) * 0.3), W * 0.86, H * 0.36)
        self.cy = int(H * 0.2) + int(self.size * 1.25) * len(lines) / 2
        self.label = None
        if label:
            ly = int(H * 0.2) + int(self.size * 1.25) * len(lines)
            def dl(c):
                dd = ImageDraw.Draw(c); f2, l2, s2 = mv.fit(dd, label, fontpath, int(min(W, H) * 0.06), W * 0.8, H * 0.14)
                mv.draw_lines(dd, l2, f2, W, ly, fg, s2)
            self.label = to_sprite(dl, W, H, start + 0.25, "slide", 0.35)
        self.cache = {}

    def render_value(self, txt):
        if txt not in self.cache:
            d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
            w = int(d.textlength(txt, font=self.f)) + 40; h = int(self.size * 1.4)
            im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((w / 2, h / 2), txt, font=self.f, fill=mv.hex2rgb(self.accent), anchor="mm",
                                     stroke_width=max(2, self.size // 14), stroke_fill=(0, 0, 0))
            if len(self.cache) > 200: self.cache.clear()
            self.cache[txt] = im
        return self.cache[txt]

    def draw(self, frame, t):
        k = (t - self.start)
        if k < 0: return
        txt = count_text(self.value, k / 0.8)
        Sprite(self.render_value(txt), self.W / 2, self.cy, self.start, "pop", 0.3).draw(frame, t)
        if self.label: self.label.draw(frame, t)

# ---------------------------------------------------------------- captions
def norm(w): return re.sub(r"[^\w]", "", unicodedata.normalize("NFKD", w.lower()).encode("ascii", "ignore").decode())

_whisper = None
def word_times(pcm, text):
    """[(start, end, word)] for 48 kHz int16 speech. faster-whisper if available, else proportional."""
    global _whisper
    words = text.split()
    try:
        os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
        from faster_whisper import WhisperModel
        if _whisper is None:
            _whisper = WhisperModel(os.environ.get("YT_STUDIO_WHISPER", "base"), device="cpu", compute_type="int8")
        a = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
        a = a[::3]  # 48k -> 16k
        segs, _ = _whisper.transcribe(a, language="es", word_timestamps=True, initial_prompt=text)
        heard = [(w.start, w.end, w.word.strip()) for s in segs for w in s.words if w.word.strip()]
        if heard:  # always show the script's words; take only the timing from what the model heard
            sm = difflib.SequenceMatcher(a=[norm(h[2]) for h in heard], b=[norm(w) for w in words], autojunk=False)
            out = []
            for op, i1, i2, j1, j2 in sm.get_opcodes():
                if op == "equal":
                    out += [(heard[i1 + k][0], heard[i1 + k][1], words[j1 + k]) for k in range(i2 - i1)]
                elif j2 > j1:  # script words the model heard differently (or not at all): spread over that span
                    t0 = heard[i1][0] if i2 > i1 else (out[-1][1] if out else 0.0)
                    t1 = heard[i2 - 1][1] if i2 > i1 else (heard[i1][0] if i1 < len(heard) else t0 + 0.3 * (j2 - j1))
                    t1 = max(t1, t0 + 0.12 * (j2 - j1)); tot = sum(len(w) + 1 for w in words[j1:j2]); c = t0
                    for w in words[j1:j2]:
                        dd = (t1 - t0) * (len(w) + 1) / tot; out.append((c, c + dd, w)); c += dd
            return out
    except Exception as e:  # noqa: BLE001
        print(f"(word timing: whisper unavailable, using estimate: {type(e).__name__})", file=sys.stderr)
    dur = len(pcm) / 2 / SR; total = sum(len(w) + 1 for w in words); t, out = 0.0, []
    for w in words:
        d = dur * (len(w) + 1) / total; out.append((t, t + d, w)); t += d
    return out

def caption_groups(wt, max_words=3):
    groups, cur = [], []
    for w in wt:
        cur.append(w)
        if len(cur) >= max_words or re.search(r"[.,;:!?]$", w[2]):
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    return groups

def keyword_index(words):
    for i, w in enumerate(words):
        if re.search(r"\d", w): return i
    cand = [(len(norm(w)), i) for i, w in enumerate(words) if len(norm(w)) >= 5]
    return max(cand)[1] if cand else None

class Captions:
    def __init__(self, W, H, fg, accent, fontpath):
        self.W, self.H, self.fg, self.accent, self.fontpath = W, H, fg, accent, fontpath
        self.size = int(min(W, H) * (0.075 if W > H else 0.07))
        self.y = H * (0.86 if W > H else 0.72)
        self.items, self.cache = [], {}

    def add(self, t0, groups):
        for gi, g in enumerate(groups):
            start = t0 + g[0][0]
            end = t0 + (groups[gi + 1][0][0] if gi + 1 < len(groups) else g[-1][1] + 0.25)
            self.items.append((start, end, [w[2] for w in g]))

    def render(self, words):
        key = tuple(words)
        if key not in self.cache:
            f = mv.font(self.fontpath, self.size)
            ki = keyword_index(words)
            up = [re.sub(r"[.,;:]$", "", w).upper() for w in words]
            d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
            space = d.textlength(" ", font=f); widths = [d.textlength(w, font=f) for w in up]
            while sum(widths) + space * (len(up) - 1) > self.W * 0.9 and f.size > 20:
                f = mv.font(self.fontpath, int(f.size * 0.9)); widths = [d.textlength(w, font=f) for w in up]; space = d.textlength(" ", font=f)
            sw = max(3, f.size // 9); w_total = int(sum(widths) + space * (len(up) - 1)) + sw * 4; h = int(f.size * 1.5)
            im = Image.new("RGBA", (w_total, h), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); x = sw * 2
            for i, (w, ww) in enumerate(zip(up, widths)):
                col = self.accent if i == ki else self.fg
                dd.text((x, h / 2), w, font=f, fill=mv.hex2rgb(col), anchor="lm", stroke_width=sw, stroke_fill=(0, 0, 0))
                x += ww + space
            self.cache[key] = im
        return self.cache[key]

    def draw(self, frame, t):
        for s, e, words in self.items:
            if s <= t < e:
                Sprite(self.render(words), self.W / 2, self.y, s, "pop", 0.18).draw(frame, t); return

# ---------------------------------------------------------------- audio synthesis
def sfx_whoosh(dur=0.35):
    n = int(SR * dur); rng = np.random.default_rng(1); x = rng.standard_normal(n)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    out, y, a0 = np.zeros(n), 0.0, 0.02
    for i in range(n):  # one-pole low-pass sweeping up
        a = a0 + 0.25 * (i / n); y += a * (x[i] - y); out[i] = y
    return (out * env / (np.abs(out).max() + 1e-9) * 0.35).astype(np.float32)

def sfx_pop(dur=0.07):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = np.linspace(500, 1300, t.size); ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-t * 55) * 0.3).astype(np.float32)

def ambient_music(seconds):
    """Soft evolving pad (Am-F-C-G), royalty-free because it is generated here."""
    n = int(SR * seconds); t = np.arange(n) / SR; out = np.zeros(n, np.float32)
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]; bar = 4.0
    for ci in range(int(seconds / bar) + 1):
        notes = chords[ci % 4]; s0 = int(ci * bar * SR); s1 = min(n, int((ci + 1) * bar * SR + SR * 1.5))
        if s0 >= n: break
        tt = t[s0:s1] - ci * bar; env = np.minimum(1, tt / 1.2) * np.minimum(1, np.maximum(0, (bar + 1.5 - tt) / 1.5))
        for m in notes + [notes[0] - 12]:
            fr = 440 * 2 ** ((m - 69) / 12)
            out[s0:s1] += (np.sin(2 * np.pi * fr * tt) + 0.3 * np.sin(2 * np.pi * fr * 2.003 * tt)) * env * 0.05
    k = int(SR * 0.004); out = np.convolve(out, np.ones(k) / k, mode="same")  # soften
    return (out / (np.abs(out).max() + 1e-9) * 0.5).astype(np.float32)

# ---------------------------------------------------------------- motion look layout
def motion_elements(mo, sc, W, H, st, glow, card_accent, at, pops, dur=5.0, host=None):
    """Build the animated elements of one scene in the 'motion' look (and 'studio', which adds the host)."""
    els, top = _motion_elements(mo, sc, W, H, st, glow, card_accent, at, pops, dur, host)
    if host is not None:
        import studio
        lay, env, prev = host[:3]
        if lay and len(host) < 4:   # in a 3D world the host is drawn by the world itself
            pos, pose, col = lay; enter = prev is None or prev[0] != pos
            h_ = studio.Host(W, H, pos, pose, at + (0.3 if enter else 0), env, enter=enter)   # host enters after the content
            if col: h_.saber_col = col
            els.append(h_)
            if enter: pops.append(at + 0.3)
    return els, top

def _motion_elements(mo, sc, W, H, st, glow, card_accent, at, pops, dur=5.0, host=None):
    els, top = [], []
    studio_look = host is not None
    icons = list(sc.get("icons", []))[:4]; chips = list(sc.get("chips", []))[:6]
    tall = H > W; tile = int(min(W, H) * 0.12)
    if sc.get("anim"):  # animated cartoon in a rounded panel (scenes.py)
        import scenes
        ill = scenes.Illustration(sc["anim"], W, H, at, dur - 0.12)
        els.append(ill); pops.append(at)
        x, y, w, h = ill.box
        spots = [(x + w - tile * 0.1, y - tile * 0.2), (x + tile * 0.1, y + h + tile * 0.05)]
        for k, ch in enumerate(icons[:2]):
            sx, sy = spots[k]
            els.append(mo.Anim(mo.icon_tile(ch, tile), sx, sy, at + 0.5 + 0.15 * k, "pop", 0.4, bob=H * 0.006, bob_phase=k,
                               rot=(8 if k == 0 else -8)))
            pops.append(at + 0.5 + 0.15 * k)
        if sc.get("kicker"):
            s_ = to_sprite(lambda c: mv.draw_kicker(c, sc["kicker"], st["accent"], st["font"]), W, H, at, "slide", 0.3)
            if s_: els.append(s_)
        return els, at
    if sc.get("title"):
        hero_y = H * (0.28 if tall else 0.33); hs = int(min(W, H) * (0.24 if tall else 0.26))
        if studio_look and host[0] and host[0][0] == "center":   # host stands below: lift the title
            hero_y = H * (0.13 if tall else 0.2); hs = int(min(W, H) * (0.18 if tall else 0.2))
        if sc.get("world") and not sc.get("globe") and not icons: pass   # the 3D world is the hero
        elif sc.get("globe"):  # a spinning 3D planet as the hero (globe3d.py)
            import globe3d
            els.append(globe3d.GlobeHero(sc["globe"], W / 2, hero_y, hs, glow, at)); pops.append(at + 0.1)
        else:
            els.append(mo.Hero(icons[0] if icons else None, W / 2, hero_y, hs, glow, at)); pops.append(at + 0.1)
        chips = (icons if sc.get("globe") else icons[1:]) + chips
        if chips:
            els += mo.chips_around(chips, W / 2, hero_y, W * (0.33 if tall else 0.26), hs * 0.85, at + 0.35, W, H, st["font"])
        if sc.get("text"):
            ty = H * (0.52 if tall else 0.66)
            if studio_look and host[0] and host[0][0] == "center": ty = H * (0.3 if tall else 0.62)
            tt = mo.title_text(sc["text"], W, H, ty, st["fg"], st["accent"], st["font"]); tt.start = at + 0.25
            els.append(tt); pops.append(at + 0.25)
        if sc.get("kicker"):
            s_ = to_sprite(lambda c: mv.draw_kicker(c, sc["kicker"], st["accent"], st["font"]), W, H, at, "slide", 0.3)
            if s_: els.append(s_)
        return els, at
    if sc.get("stat") or sc.get("bars") or (sc.get("text") and not sc.get("circles")):
        if sc.get("stat"):
            el = mo.StatCard(W, H, sc.get("kicker"), sc["stat"]["value"], sc["stat"].get("label"), card_accent, st["accent"],
                             st["font"], at, icons[0] if icons else None)
        elif sc.get("bars"):
            el = mo.BarsCard(W, H, sc["bars"], card_accent, st["accent"], st["font"], at)
        else:
            el = mo.text_card(W, H, sc.get("kicker"), sc["text"], st["accent"], st["font"], at, icons[0] if icons else None)
        els.append(el); pops.append(at)
        x, y, w, h = mo.card_box(W, H)
        rest = icons[1:] if (sc.get("stat") or sc.get("kicker")) else icons
        spots = [(x + w - tile * 0.15, y - tile * 0.25), (x + tile * 0.15, y + h + tile * 0.1),
                 (x + w + tile * 0.05, y + h * 0.55), (x - tile * 0.05, y + h * 0.3)]
        for k, ch in enumerate(rest[:4]):
            sx, sy = spots[k]
            els.append(mo.Anim(mo.icon_tile(ch, tile), sx, sy, at + 0.45 + 0.15 * k, "pop", 0.4, bob=H * 0.006, bob_phase=k,
                               rot=(-8 if k % 2 else 8)))
            pops.append(at + 0.45 + 0.15 * k)
        if chips:
            els += mo.chips_around(chips, W / 2, y + h / 2, w * 0.55, h * 0.58, at + 0.6, W, H, st["font"])
        return els, at
    # circles or empty scene: dark stage
    if sc.get("kicker"):
        s_ = to_sprite(lambda c: mv.draw_kicker(c, sc["kicker"], st["accent"], st["font"]), W, H, at, "slide", 0.3)
        if s_: top.append(s_); at += 0.12
    if sc.get("circles"):
        area = (0.14, 0.6) if tall else (0.16, 0.72)
        s_ = to_sprite(lambda c: mv.draw_circles(c, sc["circles"], st["fg"], st["font"], area), W, H, at, "fade", 0.5)
        if s_: els.append(s_); pops.append(at); at += 0.2
    # right-hand column in landscape: a huge body is drawn as a curved limb from the left edge
    slots = [(W * 0.92, H * 0.16), (W * 0.92, H * 0.4), (W * 0.92, H * 0.64), (W * 0.08, H * 0.84)] if W > H else \
            [(W * 0.15, H * 0.12), (W * 0.85, H * 0.12), (W * 0.15, H * 0.6), (W * 0.85, H * 0.6)]
    for k, ch in enumerate(icons):
        x_, y_ = slots[k]
        els.append(mo.Anim(mo.icon_tile(ch, tile), x_, y_, at + 0.1 + 0.15 * k, "pop", 0.4, bob=H * 0.006, bob_phase=k))
        pops.append(at + 0.1 + 0.15 * k)
    if chips:
        els += mo.chips_around(chips, W / 2, H * 0.45, W * 0.36, H * 0.2, at + 0.4, W, H, st["font"])
    return els + top, at

# ---------------------------------------------------------------- render
_story_scenes = []
def _story_frame(job):
    """One 3D story frame (world + overlays), rendered in a worker process."""
    si, tt = job; sc = _story_scenes[si]; frame = sc["world"].render(tt)
    for el in sc["els"]: el.draw(frame, tt)
    return frame.tobytes()

def render(a, sb, base):
    rel = lambda p: p if not p or os.path.isabs(p) else os.path.join(base, p)
    W, H = mv.SIZES.get(sb.get("format", "landscape"), mv.SIZES["landscape"])
    st = {"bg": "#101820", "fg": "#FFFFFF", "accent": "#FFD400", "font": None, **sb.get("style", {})}
    v = str(sb.get("voice", "auto"))
    voice = rel(v.split("#")[0]) + ("#" + v.split("#")[1] if "#" in v else "") if ".onnx" in v else v
    speed = sb.get("speed", 1.0); mv.PIPER.update(sb.get("piper", {})); mv.ELEVEN.update(sb.get("elevenlabs", {}))
    use_caps, use_sfx, use_prog = sb.get("captions", True), sb.get("sfx", True), sb.get("progress", True)
    tmp = tempfile.mkdtemp()
    look = sb.get("look", "motion")
    story_look = look == "story"          # the story acted out in 3D by 2D characters, narrator off-screen (story3d.py)
    studio_look = look in ("studio", "story")
    if studio_look: look = "motion"; import studio; host_env, prev_host = {}, None
    if story_look: import story3d; story3d.BASE = base
    if look == "motion":
        import motion as mo
        if not st["font"]: st["font"] = next((f for f in mo.INTER if os.path.exists(f)), None)
        glow = mv.hex2rgb(st.get("glow", "#FF9A3C")); card_accent = st.get("card_accent", "#2563EB")
        caps = studio.ChunkCaptions(W, H) if studio_look else mo.BoxCaptions(W, H, st["fg"], st["font"], H * (0.72 if H > W else 0.88))
        particles = mo.Particles(W, H, glow); bg_cache = {}
    else:
        caps = Captions(W, H, st["fg"], st["accent"], st["font"])
    scenes, voice_pcm, subs, t = [], bytearray(), [], 0.0
    pops, whooshes, fx_sounds = [], [], []
    print(f"preparing {len(sb['scenes'])} scenes…", file=sys.stderr)
    for i, sc in enumerate(sb["scenes"]):
        speech = b""
        if sc.get("narration"):
            wav = f"{tmp}/s{i}.wav"; mv.tts(sc.get("say") or sc["narration"], voice, speed, wav); speech = mv.load_pcm(wav)
        speech_s = len(speech) / 2 / SR
        want = max(mv.LEAD + speech_s + mv.TAIL if speech else 0, float(sc.get("duration", 0)), 1.0)
        frames = int(-(-want * FPS // 1)); dur = frames / FPS; n = int(round(dur * SR))
        seg = bytes(int(mv.LEAD * SR) * 2 if speech else 0) + speech
        voice_pcm += seg[:n * 2] + bytes(max(0, n * 2 - len(seg)))
        if speech:
            said = mv.clean(sc["narration"])
            subs.append((t + mv.LEAD, t + mv.LEAD + speech_s, said))
            if use_caps and story_look:
                caps.add(t + mv.LEAD, caption_groups(word_times(speech, said)), H * float(sc.get("caption_y", 0.73)))
            elif use_caps and studio_look:
                lay = studio.host_layout(sc, W, H)
                caps.add(t + mv.LEAD, caption_groups(word_times(speech, said)), studio.caption_y(lay, W, H))
            elif use_caps: caps.add(t + mv.LEAD, caption_groups(word_times(speech, said)))
        # background, a little larger for drift
        mid = None
        bw, bh = int(W * 1.1), int(H * 1.1)
        if story_look: bg = None
        elif studio_look and not sc.get("image"):
            kind = sc.get("bg") if sc.get("bg") in ("studio", "stage", "stars", "space") else ("stage" if sc.get("title") else "studio")
            if kind not in bg_cache: bg_cache[kind] = studio.layers(kind, bw, bh)
            bg, mid = bg_cache[kind]
        elif look == "motion" and not sc.get("image"):
            kind = "stars" if sc.get("bg", st["bg"]) == "stars" else "smoke"
            if kind not in bg_cache:
                bg_cache[kind] = mo.smoke_background(bw, bh, kind, mv.hex2rgb(st.get("smoke", "#3A3F55")), glow)
            bg = bg_cache[kind]
        else:
            bg = mv.background(bw, bh, sc.get("bg", st["bg"]), rel(sc.get("image"))).convert("RGB")
        if look == "motion" and story_look:
            sp = sc.get("story", {"set": "field"})
            world = story3d.Story(sp, W, H, t, dur, FPS, seed=i)
            els = [story3d.Overlay(sp, W, H, t, dur, studio.BLACK_FONT[0] if os.path.exists(studio.BLACK_FONT[0]) else st["font"])]
            if i > 0: whooshes.append(t)
            ev = world.events()
            for e in ev:
                if e.get("sound"): fx_sounds.append((e["t"], e["sound"]))
            if sp.get("big"): pops.append(t + dur * float(sp["big"].get("at", 0.25)))
            for k in range(len(sp.get("icons", []))): pops.append(t + dur * float(sp.get("icons_at", 0.2)) + k * float(sp.get("icons_step", 0.3)))
            trans = sc.get("transition", ["zoom", "whip", "wipe"][i % 3] if i > 0 else "none")
            scenes.append({"start": t, "frames": frames, "bg": None, "mid": None, "world": world, "els": els, "fx": ev, "focus": None, "trans": trans, "dur": dur})
            t += dur
            continue
        if look == "motion":
            hl = None
            if studio_look:
                lay = studio.host_layout(sc, W, H); hl = (lay, host_env, prev_host); prev_host = lay
                if sc.get("world"):   # 2D host as a cut-out inside a 3D world (world3d.py)
                    import world3d
                    world = world3d.World(sc["world"], W, H, lay, host_env, t + 0.12, dur, FPS); hl = (lay, host_env, prev_host, "world")
                else: world = None
            els, at = motion_elements(mo, sc, W, H, st, glow, card_accent, t + 0.12, pops, dur, hl)
            if i > 0: whooshes.append(t)
            ev, focus = [], None
            for el in els:
                if hasattr(el, "events"): ev += el.events()
                if hasattr(el, "box") and type(el).__name__ == "Illustration":
                    bx, by, bw_, bh_ = el.box; focus = (bx + bw_ / 2, by + bh_ / 2)
            cam = sc.get("camera")
            if cam:
                fxy = cam.get("focus", [0.5, 0.45])
                ev.append({"t": t + dur * cam.get("at", 0.3), "zoom": cam.get("zoom", 0.12), "focus": (W * fxy[0], H * fxy[1]), "dur": cam.get("dur", 0.8)})
            if sc.get("shake_at") is not None: ev.append({"t": t + dur * sc["shake_at"], "shake": 18})
            for e in ev:
                snd = e.get("sound", "boom" if e.get("shake", 0) >= 12 else ("sparkle" if "burst" in e else None))
                if snd: fx_sounds.append((e["t"], snd))
            trans = sc.get("transition", ["zoom", "whip", "wipe"][i % 3] if i > 0 else "none")
            scenes.append({"start": t, "frames": frames, "bg": bg, "mid": mid, "world": world if studio_look else None, "els": els, "fx": ev, "focus": focus, "trans": trans, "dur": dur})
            t += dur
            continue
        # elements, staggered
        els, top, at = [], [], t + 0.12
        if sc.get("kicker"):  # drawn last so big visuals never cover it
            s_ = to_sprite(lambda c: mv.draw_kicker(c, sc["kicker"], st["accent"], st["font"]), W, H, at, "slide", 0.3)
            if s_: top.append(s_); at += 0.12
        if sc.get("circles"):
            s_ = to_sprite(lambda c: mv.draw_circles(c, sc["circles"], st["fg"], st["font"]), W, H, at, "pop", 0.5)
            if s_: els.append(s_); pops.append(at); at += 0.2
        if sc.get("stat"):
            els.append(StatSprite(sc["stat"]["value"], sc["stat"].get("label"), W, H, st["fg"], st["accent"], st["font"], at)); pops.append(at); at += 0.2
        visual = sc.get("stat") or sc.get("circles")
        if sc.get("text") and (not visual or not use_caps):
            fn = (lambda c: mv.draw_caption(c, sc["text"], st["fg"], st["font"])) if visual else \
                 (lambda c: mv.draw_text(c, sc["text"], st["fg"], st["accent"], st["font"], sc.get("title", False)))
            s_ = to_sprite(fn, W, H, at, "pop", 0.4)
            if s_: els.append(s_); pops.append(at); at += 0.15
        size = int(min(W, H) * 0.13)
        slots = [(W * 0.1, H * 0.16), (W * 0.9, H * 0.16), (W * 0.1, H * 0.4), (W * 0.9, H * 0.4)] if W > H else \
                [(W * 0.15, H * 0.12), (W * 0.85, H * 0.12), (W * 0.15, H * 0.5), (W * 0.85, H * 0.5)]
        for k, ch in enumerate(sc.get("icons", [])[:4]):
            tile = emoji_tile(ch, size); x, y = slots[k]
            els.append(Sprite(tile, x, y, at + 0.1 + 0.15 * k, "pop", 0.35)); pops.append(at + 0.1 + 0.15 * k)
        if i > 0: whooshes.append(t)
        scenes.append({"start": t, "frames": frames, "bg": bg, "els": els + top})
        t += dur
    total = t
    if studio_look: host_env["a"] = studio.voice_envelope(voice_pcm, SR, FPS); host_env["fps"] = FPS
    # ---- video: frame by frame into ffmpeg
    print(f"rendering {int(total * FPS)} frames…", file=sys.stderr)
    video = f"{tmp}/video.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", video],
                           stdin=subprocess.PIPE)
    bar_h = max(6, H // 140); accent = mv.hex2rgb(st["accent"])
    fi = 0
    if look == "motion":
        import fx as FX
        prev_last = None; S = min(W, H)
        near = studio.NearBokeh(W, H) if studio_look and not story_look else None
        pool = None
        if story_look and (os.cpu_count() or 1) > 1:     # frames are independent: use every core
            import multiprocessing as mp
            _story_scenes[:] = scenes; pool = mp.get_context("fork").Pool(os.cpu_count())
        for si, sc in enumerate(scenes):
            ready = pool.imap(_story_frame, [(si, (fi + q) / FPS) for q in range(sc["frames"])]) if pool else None
            bg = sc["bg"]; bw, bh = bg.size if bg is not None else (W, H); ev = sc["fx"]; bursts = FX.Bursts(ev, S); trans = sc["trans"]
            for f in range(sc["frames"]):
                tt = fi / FPS; k = f / max(1, sc["frames"] - 1); lt = tt - sc["start"]
                z, fx_, fy_ = FX.camera(ev, sc["start"], sc["dur"], W, H, lt, sc["focus"])
                # parallax: one slow continuous pan; far moves least, mid more, front most, near bokeh fastest
                px = math.sin(tt * 0.42) * 0.7 + math.sin(tt * 1.05 + 1) * 0.3; py = math.cos(tt * 0.33)
                mx, my = (bw - W) / 2, (bh - H) / 2
                ox = mx + px * W * 0.012 + (k - 0.5) * W * 0.02; oy = my + py * H * 0.006
                if story_look:   # 3D story: the camera already moves; overlays straight onto the frame
                    if ready: frame = Image.frombytes("RGBA", (W, H), next(ready))
                    else:
                        frame = sc["world"].render(tt)
                        for el in sc["els"]: el.draw(frame, tt)
                    dx, dy = FX.shake(ev, tt, fi)
                    if dx or dy: frame = FX.offset(frame, int(dx), int(dy))
                    FX.flash(frame, ev, tt)
                    frame = FX.transition(trans, prev_last, frame, f / (0.32 * FPS)) if trans != "zoom" else frame
                    if f == sc["frames"] - 1: prev_last = frame.copy()
                    if use_caps: caps.draw(frame, tt)
                    if use_prog: ImageDraw.Draw(frame).rectangle([0, H - bar_h, int(W * tt / total), H], fill=accent + (255,))
                    enc.stdin.write(frame.convert("RGB").tobytes()); fi += 1
                    continue
                if sc.get("world") is not None: frame = sc["world"].render(tt)
                else: frame = bg.crop((int(ox), int(oy), int(ox) + W, int(oy) + H)).convert("RGBA")
                if sc.get("mid") is not None and sc.get("world") is None:
                    ox2 = min(max(mx + px * W * 0.026 + (k - 0.5) * W * 0.035, 0), bw - W); oy2 = min(max(my + py * H * 0.012, 0), bh - H)
                    frame.alpha_composite(sc["mid"].crop((int(ox2), int(oy2), int(ox2) + W, int(oy2) + H)))
                if not story_look: particles.draw(frame, tt)
                # constant micro-movement, so the picture never sits still (even in pauses)
                z *= 1 + 0.006 * math.sin(tt * 1.3)
                mdx = int(-px * W * 0.012 + S * 0.0035 * math.sin(tt * 1.7)); mdy = int(-py * H * 0.004 + S * 0.0035 * math.sin(tt * 1.15 + 1))
                layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                for el in sc["els"]: el.draw(layer, tt)
                bursts.draw(layer, tt)
                layer = FX.zoom(layer, z, fx_, fy_)
                dx, dy = FX.shake(ev, tt, fi)
                frame.alpha_composite(FX.offset(layer, int(dx + mdx), int(dy + mdy)))
                if near is not None: near.draw(frame, tt, -px)
                FX.flash(frame, ev, tt)
                if trans == "zoom":
                    pk = f / (0.28 * FPS)
                    if pk < 1:
                        zz = 1 + 0.07 * (1 - ease_out_cubic(pk)); frame = FX.zoom(frame, zz, W / 2, H / 2)
                    if f < 5 and prev_last is not None: frame = frame.filter(ImageFilter.GaussianBlur(S / 70 * (1 - f / 5)))
                else:
                    frame = FX.transition(trans, prev_last, frame, f / (0.32 * FPS))
                if f == sc["frames"] - 1: prev_last = frame.copy()
                if use_caps: caps.draw(frame, tt)
                if use_prog:
                    ImageDraw.Draw(frame).rectangle([0, H - bar_h, int(W * tt / total), H], fill=accent + (255,))
                enc.stdin.write(frame.convert("RGB").tobytes()); fi += 1
            print(f"  {fi}/{int(total * FPS)} frames", file=sys.stderr, flush=True)
        if pool: pool.close(); pool.join()
    for sc in (scenes if look != "motion" else []):
        bg = sc["bg"]; bw, bh = bg.size
        for f in range(sc["frames"]):
            tt = fi / FPS; k = f / max(1, sc["frames"] - 1)
            ox = (bw - W) * (0.2 + 0.6 * k); oy = (bh - H) * (0.5 + 0.3 * math.sin(k * math.pi) - 0.15)
            frame = bg.crop((int(ox), int(oy), int(ox) + W, int(oy) + H)).convert("RGBA")
            if look == "motion": particles.draw(frame, tt)
            for el in sc["els"]: el.draw(frame, tt)
            # punch-zoom on scene entry
            pk = f / (0.28 * FPS)
            if pk < 1:
                z = 1 + 0.07 * (1 - ease_out_cubic(pk)); zw, zh = int(W * z), int(H * z)
                big = frame.resize((zw, zh), Image.BILINEAR); frame = big.crop(((zw - W) // 2, (zh - H) // 2, (zw - W) // 2 + W, (zh - H) // 2 + H))
            if sc.get("blur") and f < 5:
                frame = frame.filter(ImageFilter.GaussianBlur(min(W, H) / 70 * (1 - f / 5)))
            if use_caps: caps.draw(frame, tt)
            if use_prog:
                ImageDraw.Draw(frame).rectangle([0, H - bar_h, int(W * tt / total), H], fill=accent + (255,))
            enc.stdin.write(frame.convert("RGB").tobytes()); fi += 1
        print(f"  {fi}/{int(total * FPS)} frames", file=sys.stderr, flush=True)
    enc.stdin.close(); enc.wait()
    if enc.returncode: sys.exit("video encoding failed")
    # ---- audio: voice (mastered) + sfx + music
    n = int(round(total * SR))
    vtrack = np.frombuffer(bytes(voice_pcm), np.int16).astype(np.float32)[:n] / 32768
    vtrack = np.pad(vtrack, (0, max(0, n - vtrack.size)))
    raw_v = f"{tmp}/voice.f32"; vtrack.astype(np.float32).tofile(raw_v)
    fx = np.zeros(n, np.float32)
    if use_sfx:
        wh, pp = sfx_whoosh(), sfx_pop()
        for s in whooshes:
            i0 = max(0, int((s - 0.18) * SR)); fx[i0:i0 + wh.size] += wh[:max(0, n - i0)]
        for s in pops:
            i0 = int(s * SR); fx[i0:i0 + pp.size] += pp[:max(0, n - i0)]
        if fx_sounds:
            import fx as FX
            bank = {"boom": FX.boom(SR), "sparkle": FX.sparkle(SR), "saber": FX.saber(SR), "whoosh": sfx_whoosh(0.5)}
            for s, name in fx_sounds:
                snd = bank.get(name)
                if snd is None: continue
                i0 = max(0, int(s * SR)); fx[i0:i0 + snd.size] += snd[:max(0, n - i0)]
    music = sb.get("music", "ambient")
    mtrack = np.zeros(n, np.float32)
    if music == "ambient":
        m = ambient_music(total)[:n]; mtrack[:m.size] = m * float(sb.get("music_volume", 0.10))
    elif music and music != "none" and os.path.exists(rel(music)):
        m = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", rel(music), "-t", f"{total:.3f}",
                                          "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout, np.float32)
        mtrack[:m.size] = m[:n] * float(sb.get("music_volume", 0.12))
    if mtrack.any():
        fade = int(SR * 2); mtrack[-fade:] *= np.linspace(1, 0, fade)
    bed = f"{tmp}/bed.f32"; (fx + mtrack).astype(np.float32).tofile(bed)
    voice_chain = mv.MASTER.split(",loudnorm")[0]
    mv.run(["ffmpeg", "-y", "-i", video,
            "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", raw_v,
            "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", bed,
            "-filter_complex", f"[1:a]{voice_chain}[v];[v][2:a]amix=inputs=2:duration=first:normalize=0,"
                               f"loudnorm=I=-14:TP=-1.5:LRA=9[a]",
            "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
            "-t", f"{total:.3f}", "-movflags", "+faststart", a.output])
    srt = os.path.splitext(a.output)[0] + ".srt"
    open(srt, "w").write("".join(f"{k}\n{mv.srt_time(s)} --> {mv.srt_time(e)}\n{txt}\n\n" for k, (s, e, txt) in enumerate(subs, 1)))
    import shutil; shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps({"video": a.output, "subtitles": srt, "seconds": round(total, 2), "size": f"{W}x{H}", "edit": "dynamic", "look": look}))
