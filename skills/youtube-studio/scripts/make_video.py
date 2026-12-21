#!/usr/bin/env python3
"""Build a narrated video from a JSON storyboard, plus thumbnails.

  make_video.py render storyboard.json -o out.mp4      # video + out.srt
  make_video.py thumbnail "BIG TEXT" -o thumb.jpg [--image bg.jpg] [--accent "#FFD400"]

Storyboard (JSON):
{
  "format": "short" | "landscape",          # 1080x1920 or 1920x1080 (default landscape)
  "edit": "dynamic" | "simple",              # dynamic (default): animated captions, pop-ins, sfx, music;
                                             # see dynamic.py for its extra keys ("icons", "music", ...)
  "look": "motion" | "classic",              # motion (default): cards, light rays, chips, bars, boxed captions
                                             # (see motion.py for "chips", "bars", style "card_accent"/"glow")
  "voice": "auto",                           # auto = piper sharvard (male) if installed, else espeak-ng;
                                             # or an espeak-ng voice name, or a path to a piper .onnx model ("#1" = speaker 1),
                                             # or "elevenlabs:<voice name or ID>" (needs an ElevenLabs API key)
  "elevenlabs": {"model": "eleven_v4", "language": "es"},  # optional; narration may use tags like [whispers]
  "speed": 1.0,                              # narration speed factor
  "piper": {"noise_scale": 0.5, "noise_w": 0.6, "sentence_silence": 0.3},  # optional voice tuning
                                             # also "pitch": 1.26 (higher, brighter) and "tempo": 1.07 (faster)
  "music": "music.mp3", "music_volume": 0.12, # optional background music
  "style": {"bg": "#101820", "fg": "#FFFFFF", "accent": "#FFD400", "font": "/path/font.ttf"},
  "scenes": [
    {"text": "On-screen text", "narration": "What the voice says", "image": "img.jpg",
     "duration": 4, "bg": "#223344" | "stars", "title": true,
     "kicker": "DATO #3",                                    # small label at the top
     "stat": {"value": "109", "label": "Tierras de lado a lado"},  # big number
     "circles": [{"label": "Tierra", "size": 12742, "color": "#3FA7FF"},
                 {"label": "Sol", "size": 1392700, "color": "#FFB000"}]}  # true-scale comparison
  ]   # with stat/circles, "text" becomes a caption in the lower band
}
A scene's length is its narration length + 0.6 s, or "duration" if longer / no narration.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, textwrap, wave
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
SIZES = {"short": (1080, 1920), "landscape": (1920, 1080)}

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(f"command failed: {' '.join(cmd[:3])}...\n{r.stderr[-1500:]}")
    return r.stdout

def font(path, size):
    for p in [path] + FONTS:
        if p and os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)

def hex2rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def cover(img, W, H):
    r = max(W / img.width, H / img.height)
    img = img.resize((int(img.width * r) + 1, int(img.height * r) + 1), Image.LANCZOS)
    x, y = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((x, y, x + W, y + H))

def starfield(W, H, seed=7):
    import random
    rnd = random.Random(seed)
    img = Image.new("RGB", (W, H), (6, 10, 24))
    glow = Image.radial_gradient("L").resize((W * 2, H * 2)).crop((W // 2, H // 2, W // 2 + W, H // 2 + H))
    img = Image.composite(img, Image.new("RGB", (W, H), (22, 32, 70)), glow)
    d = ImageDraw.Draw(img)
    for _ in range(int(W * H / 2500)):
        x, y, b = rnd.randrange(W), rnd.randrange(H), rnd.randint(90, 255)
        r = rnd.choice([0, 0, 0, 1, 1, 2]) * W / 1920
        d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, min(255, b + 20)))
    return img

def background(W, H, bg, image):
    if bg == "stars": return starfield(W, H)
    if image and os.path.exists(image):
        img = cover(Image.open(image).convert("RGB"), W, H)
        dark = Image.new("RGB", (W, H), (0, 0, 0))
        return Image.blend(img, dark, 0.45)
    base = Image.new("RGB", (W, H), hex2rgb(bg))
    top = Image.new("RGB", (W, H), tuple(min(255, c + 40) for c in hex2rgb(bg)))
    mask = Image.linear_gradient("L").resize((W, H))
    return Image.composite(base, top, mask)

def wrap(d, text, f, maxw):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split():
            test = f"{cur} {w}".strip()
            if d.textlength(test, font=f) <= maxw or not cur: cur = test
            else: lines.append(cur); cur = w
        lines.append(cur)
    return lines

def draw_text(img, text, fg, accent, fontpath, title=False, scale=1.0):
    W, H = img.size
    d = ImageDraw.Draw(img)
    size = int(min(W, H) * (0.11 if title else 0.075) * scale)
    maxw = W * 0.82
    for _ in range(15):  # shrink until it fits
        f = font(fontpath, size)
        lines = wrap(d, text, f, maxw)
        lh = int(size * 1.25)
        if lh * len(lines) < H * (0.6 if title else 0.45) and all(d.textlength(l, font=f) <= maxw for l in lines): break
        size = int(size * 0.9)
    y = (H - lh * len(lines)) // 2
    for line in lines:
        w = d.textlength(line, font=f)
        d.text(((W - w) / 2, y), line, font=f, fill=hex2rgb(fg),
               stroke_width=max(2, size // 14), stroke_fill=(0, 0, 0))
        y += lh
    if title:
        bw = int(W * 0.18); d.rectangle([(W - bw) // 2, y + 10, (W + bw) // 2, y + 10 + max(6, size // 10)], fill=hex2rgb(accent))
    return img

# Steadier, clearer piper delivery than the defaults (0.667 / 0.8): less wobble in timbre and rhythm.
PIPER = {"noise_scale": 0.5, "noise_w": 0.6, "sentence_silence": 0.3}
FPS, SR = 30, 48000
LEAD, TAIL = 0.2, 0.45   # silence before / after each scene's narration (seconds)
MASTER = ("highpass=f=70,acompressor=threshold=0.1:ratio=3:attack=5:release=120:makeup=1.6,"
          "loudnorm=I=-15:TP=-1.5:LRA=9")
ELEVEN = {}  # from storyboard "elevenlabs": {"model": "eleven_v4", "language": "es"}
TAGS = re.compile(r"\s*\[[^\]]+\]\s*")  # ElevenLabs audio tags like [whispers]: spoken, never shown
def clean(text): return re.sub(r"\s{2,}", " ", TAGS.sub(" ", text)).strip()
PIPER_DEFAULT = os.path.expanduser("~/.local/share/piper/es_ES-sharvard-medium.onnx")  # speaker 0 = male

def draw_lines(d, lines, f, W, y, fg, size):
    lh = int(size * 1.25)
    for line in lines:
        w = d.textlength(line, font=f)
        d.text(((W - w) / 2, y), line, font=f, fill=hex2rgb(fg), stroke_width=max(2, size // 14), stroke_fill=(0, 0, 0))
        y += lh
    return y

def fit(d, text, fontpath, size, maxw, maxh):
    for _ in range(20):
        f = font(fontpath, size); lines = wrap(d, text, f, maxw)
        if int(size * 1.25) * len(lines) <= maxh and all(d.textlength(l, font=f) <= maxw for l in lines): break
        size = int(size * 0.9)
    return f, lines, size

def draw_kicker(img, text, accent, fontpath):
    W, H = img.size; d = ImageDraw.Draw(img)
    f = font(fontpath, int(min(W, H) * 0.04)); w = d.textlength(text.upper(), font=f)
    pad = int(min(W, H) * 0.018); x = (W - w) / 2; y = int(H * 0.07)
    d.rounded_rectangle([x - pad * 1.5, y - pad, x + w + pad * 1.5, y + f.size + pad], radius=pad, fill=hex2rgb(accent))
    d.text((x, y - f.size * 0.05), text.upper(), font=f, fill=(15, 15, 15))

def draw_caption(img, text, fg, fontpath):
    """Text in the lower band, used when the scene has a visual."""
    W, H = img.size; d = ImageDraw.Draw(img)
    f, lines, size = fit(d, text, fontpath, int(min(W, H) * 0.06), W * 0.86, H * 0.2)
    lh = int(size * 1.25); draw_lines(d, lines, f, W, int(H * 0.93) - lh * len(lines), fg, size)

def draw_stat(img, value, label, fg, accent, fontpath):
    W, H = img.size; d = ImageDraw.Draw(img)
    f, lines, size = fit(d, value, fontpath, int(min(W, H) * 0.3), W * 0.86, H * 0.36)
    y = int(H * 0.2)
    y = draw_lines(d, lines, f, W, y, accent, size)
    if label:
        f2, l2, s2 = fit(d, label, fontpath, int(min(W, H) * 0.06), W * 0.8, H * 0.14)
        draw_lines(d, l2, f2, W, y, fg, s2)

def shade(rgb, k): return tuple(max(0, min(255, int(c * k))) for c in rgb)

def draw_circles(img, items, fg, fontpath, area=(0.16, 0.72)):
    """Side-by-side circles with true size ratios. If the largest is too big to show whole,
    it is drawn as a huge arc rising from the left edge ("edge" mode)."""
    W, H = img.size; d = ImageDraw.Draw(img)
    top, bot = int(H * area[0]), int(H * area[1]); avail_h = bot - top
    sizes = [float(i["size"]) for i in items]; big, small = max(sizes), min(sizes)
    fl = font(fontpath, int(min(W, H) * 0.035))
    def circle(cx, cy, r, color):
        c = hex2rgb(color)
        n = max(2, min(40, int(r / 3)))
        for k in range(n, 0, -1):  # soft radial shading
            rr = r * k / n; d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=shade(c, 0.7 + 0.45 * (1 - k / n)))
    def label(cx, y, text):
        w = d.textlength(text, font=fl)
        d.text((cx - w / 2, y), text, font=fl, fill=hex2rgb(fg), stroke_width=2, stroke_fill=(0, 0, 0))
    min_d = 3
    def tag(cx, cy, r, text):  # label with a pointer for tiny bodies
        if r * 2 >= 24: label(cx, bot + 8, text); return
        y0 = cy - r - 8; y1 = y0 - H * 0.09
        d.line([(cx, y0), (cx, y1)], fill=hex2rgb(fg), width=max(2, W // 900))
        w = d.textlength(text, font=fl)
        d.text((cx - w / 2, y1 - fl.size - 6), text, font=fl, fill=hex2rgb(fg), stroke_width=2, stroke_fill=(0, 0, 0))
    if big / small * min_d <= avail_h:  # everything fits whole, true scale
        scale = avail_h / big
        diam = [max(min_d, s_ * scale) for s_ in sizes]
        gap = W * 0.05; total = sum(diam) + gap * (len(diam) - 1)
        if total > W * 0.9:
            scale *= W * 0.9 / total; diam = [max(min_d, s_ * scale) for s_ in sizes]; total = sum(diam) + gap * (len(diam) - 1)
        x = (W - total) / 2
        for it, dm in zip(items, diam):
            cx, cy = x + dm / 2, bot - dm / 2
            circle(cx, cy, dm / 2, it.get("color", "#FFD400")); tag(cx, cy, dm / 2, it["label"]); x += dm + gap
    else:  # edge mode: a giant curved limb from the left, the rest at true scale on the right
        order = sorted(range(len(items)), key=lambda i: -sizes[i]); gi = order[0]; rest = order[1:]
        R = H * 2.2; scale = 2 * R / big
        cy = (top + bot) / 2; edge_x = W * 0.5; cx = edge_x - R
        c = hex2rgb(items[gi].get("color", "#FFB000"))
        bands = 24
        for k in range(bands + 1):  # smooth limb darkening
            kk = 0.7 + 0.4 * (k / bands); r = R - (R * 0.05) * (k / bands)
            pts = [(0, 0)]
            for yy in range(0, H + 1, 6):
                dy = yy - cy; dx = (r * r - dy * dy) ** 0.5 if r * r > dy * dy else -1e9
                pts.append((max(0, cx + dx), yy))
            pts.append((0, H)); d.polygon(pts, fill=shade(c, kk))
        d.text((W * 0.08, top), items[gi]["label"], font=fl, fill=(20, 20, 20))
        x = edge_x + W * 0.08
        for i in rest:
            dm = max(min_d, sizes[i] * scale); ccx = x + dm / 2; ccy = cy
            circle(ccx, ccy, dm / 2, items[i].get("color", "#3FA7FF")); tag(ccx, ccy, dm / 2, items[i]["label"]); x += max(dm, W * 0.06) + W * 0.05

def elevenlabs_voice_id(name_or_id):
    """Accepts a voice ID or a name: looks in My Voices, then in the shared Voice Library."""
    import requests
    h = {"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "injected-by-proxy")}
    if re.fullmatch(r"[A-Za-z0-9]{20}", name_or_id): return name_or_id
    r = requests.get("https://api.elevenlabs.io/v1/voices", headers=h, timeout=30)
    if r.status_code == 401: sys.exit("ElevenLabs: missing or invalid API key")
    for v in r.json().get("voices", []):
        if v["name"].lower().startswith(name_or_id.lower()): return v["voice_id"]
    r = requests.get("https://api.elevenlabs.io/v1/shared-voices", params={"search": name_or_id, "page_size": 10}, headers=h, timeout=30)
    vs = r.json().get("voices", []) if r.ok else []
    if not vs: sys.exit(f"ElevenLabs: no voice named '{name_or_id}' in My Voices or the Voice Library")
    v = vs[0]; print(f"(ElevenLabs library voice: {v['name']} — {v.get('description', '')[:80]})", file=sys.stderr)
    return v["voice_id"]

def elevenlabs_tts(text, voice, speed, out_wav):
    import requests, hashlib
    vid = elevenlabs_voice_id(voice)
    model = ELEVEN.get("model") or os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2")
    cache = os.path.expanduser(f"~/.cache/youtube-studio/tts/{hashlib.sha1(f'{vid}|{model}|{speed}|{ELEVEN.get("language", "es")}|{text}'.encode()).hexdigest()}.pcm")
    if not os.path.exists(cache):  # cache so re-renders don't spend credits again
        r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}", params={"output_format": "pcm_22050"},
                          headers={"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "injected-by-proxy")},
                          json={"text": text, "model_id": model, "language_code": ELEVEN.get("language", "es"),
                                "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "speed": max(0.7, min(1.2, speed))}},
                          timeout=120)
        if r.status_code != 200: sys.exit(f"ElevenLabs TTS failed ({r.status_code}): {r.text[:300]}")
        os.makedirs(os.path.dirname(cache), exist_ok=True); open(cache, "wb").write(r.content)
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050); w.writeframes(open(cache, "rb").read())

def tts(text, voice, speed, out_wav):
    if voice.startswith("elevenlabs:"): return elevenlabs_tts(text, voice.split(":", 1)[1], speed, out_wav)
    text = clean(text)
    if voice == "auto": voice = PIPER_DEFAULT + "#0" if os.path.exists(PIPER_DEFAULT) else "es-419"
    spk = "0"
    if ".onnx#" in voice: voice, spk = voice.split("#", 1)
    if voice.endswith(".onnx") and os.path.exists(voice):
        p = subprocess.run([sys.executable, "-m", "piper", "-m", voice, "-s", spk, "-f", out_wav,
                            "--length-scale", str(round(1 / speed, 3)),
                            "--noise-scale", str(PIPER["noise_scale"]), "--noise-w-scale", str(PIPER["noise_w"]),
                            "--sentence-silence", str(PIPER["sentence_silence"])], input=text, text=True, capture_output=True)
        if p.returncode == 0:
            pitch, tempo = float(PIPER.get("pitch", 1.0)), float(PIPER.get("tempo", 1.0))
            if pitch != 1.0 or tempo != 1.0:   # brighter / faster delivery: shift pitch, keep or set the pace
                with wave.open(out_wav) as w: sr = w.getframerate()
                tmp = out_wav + ".shift.wav"
                run(["ffmpeg", "-y", "-v", "error", "-i", out_wav, "-af", f"asetrate={sr * pitch:.0f},aresample={sr},atempo={tempo / pitch:.4f}",
                     "-ac", "1", "-c:a", "pcm_s16le", tmp])
                os.replace(tmp, out_wav)
            return
        print(f"(piper failed, using espeak-ng) {p.stderr[-300:]}", file=sys.stderr)
        voice = "es-419"
    if not shutil.which("espeak-ng"): sys.exit("no TTS: install espeak-ng (apt-get install espeak-ng) or piper-tts + a voice")
    run(["espeak-ng", "-v", voice, "-s", str(int(165 * speed)), "-w", out_wav, text])

def wav_len(path):
    with wave.open(path) as w: return w.getnframes() / w.getframerate()

def srt_time(t):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"

def load_pcm(path):
    """Any audio file -> mono 48 kHz int16 samples (bytes)."""
    return subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                          capture_output=True, check=True).stdout

def render(a):
    sb = json.load(open(a.storyboard))
    base = os.path.dirname(os.path.abspath(a.storyboard))
    ELEVEN.update(sb.get("elevenlabs", {}))
    if sb.get("edit", "dynamic") == "dynamic":  # animated, high-retention edit (see dynamic.py)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import dynamic; return dynamic.render(a, sb, base)
    rel = lambda p: p if not p or os.path.isabs(p) else os.path.join(base, p)
    W, H = SIZES.get(sb.get("format", "landscape"), SIZES["landscape"])
    st = {"bg": "#101820", "fg": "#FFFFFF", "accent": "#FFD400", "font": None, **sb.get("style", {})}
    v = str(sb.get("voice", "auto"))
    voice = rel(v.split("#")[0]) + ("#" + v.split("#")[1] if "#" in v else "") if ".onnx" in v else v
    speed = sb.get("speed", 1.0)
    PIPER.update(sb.get("piper", {}))
    tmp = tempfile.mkdtemp(); clips, subs, audio, t = [], [], bytearray(), 0.0
    for i, sc in enumerate(sb["scenes"]):
        img = background(W, H, sc.get("bg", st["bg"]), rel(sc.get("image")))
        visual = sc.get("stat") or sc.get("circles")
        if sc.get("circles"): draw_circles(img, sc["circles"], st["fg"], st["font"])
        if sc.get("stat"): draw_stat(img, sc["stat"]["value"], sc["stat"].get("label"), st["fg"], st["accent"], st["font"])
        if sc.get("kicker"): draw_kicker(img, sc["kicker"], st["accent"], st["font"])
        if sc.get("text"):
            if visual: draw_caption(img, sc["text"], st["fg"], st["font"])
            else: draw_text(img, sc["text"], st["fg"], st["accent"], st["font"], sc.get("title", False))
        png = f"{tmp}/s{i}.png"; img.save(png)
        # audio: lead silence + speech + tail, padded to a whole number of frames
        speech = b""
        if sc.get("narration"):
            wav = f"{tmp}/s{i}.wav"; tts(sc["narration"], voice, speed, wav); speech = load_pcm(wav)
        speech_s = len(speech) / 2 / SR
        want = max(LEAD + speech_s + TAIL if speech else 0, float(sc.get("duration", 0)), 1.0)
        frames = int(-(-want * FPS // 1)); dur = frames / FPS
        n = int(round(dur * SR))
        seg = bytes(int(LEAD * SR) * 2 if speech else 0) + speech
        audio += seg[:n * 2] + bytes(max(0, n * 2 - len(seg)))
        zoom = f"zoompan=z='min(zoom+0.0006,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}"
        clip = f"{tmp}/c{i}.mp4"
        run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", png, "-vf", f"scale={W*2}:{H*2},{zoom},format=yuv420p",
             "-frames:v", str(frames), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an", clip])
        clips.append(clip)
        if speech: subs.append((t + LEAD, t + LEAD + speech_s, clean(sc["narration"])))
        t += dur
    raw = f"{tmp}/voice.raw"; open(raw, "wb").write(audio)
    lst = f"{tmp}/list.txt"; open(lst, "w").write("".join(f"file '{c}'\n" for c in clips))
    video = f"{tmp}/video.mp4"; run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", video])
    cmd = ["ffmpeg", "-y", "-i", video, "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", raw]
    music = rel(sb.get("music"))
    if music and os.path.exists(music):
        vol = sb.get("music_volume", 0.12)
        cmd += ["-stream_loop", "-1", "-i", music, "-filter_complex",
                f"[1:a]{MASTER}[v];[2:a]volume={vol},afade=t=out:st={max(0, t-2):.2f}:d=2[m];"
                f"[v][m]amix=inputs=2:duration=first:normalize=0[a]"]
    else:
        cmd += ["-filter_complex", f"[1:a]{MASTER}[a]"]
    run(cmd + ["-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
               "-t", f"{t:.3f}", "-movflags", "+faststart", a.output])
    srt = os.path.splitext(a.output)[0] + ".srt"
    open(srt, "w").write("".join(f"{n}\n{srt_time(s)} --> {srt_time(e)}\n{txt}\n\n" for n, (s, e, txt) in enumerate(subs, 1)))
    shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps({"video": a.output, "subtitles": srt, "seconds": round(t, 2), "size": f"{W}x{H}"}))

def thumbnail(a):
    W, H = 1280, 720
    img = background(W, H, a.bg, a.image)
    if a.image: img = img.filter(ImageFilter.GaussianBlur(1))
    d = ImageDraw.Draw(img)
    if a.circles:
        x0 = int(W * 0.5); right = img.crop((x0, 0, W, H))
        draw_circles(right, json.loads(a.circles), "#FFFFFF", a.font, area=(0.1, 0.86)); img.paste(right, (x0, 0))
        f, lines, size = fit(d, a.text.upper(), a.font, int(H * 0.16), W * 0.46, H * 0.8)
        y = (H - int(size * 1.25) * len(lines)) // 2
        for line in lines:
            d.text((W * 0.04, y), line, font=f, fill=(255, 255, 255), stroke_width=max(3, size // 10), stroke_fill=(0, 0, 0)); y += int(size * 1.25)
    else:
        draw_text(img, a.text.upper(), "#FFFFFF", a.accent, a.font, title=True, scale=1.6)
    d.rectangle([0, H - 24, W, H], fill=hex2rgb(a.accent))
    img.save(a.output, quality=92)
    print(json.dumps({"thumbnail": a.output, "size": f"{W}x{H}"}))

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sp = p.add_subparsers(dest="cmd", required=True)
r = sp.add_parser("render"); r.add_argument("storyboard"); r.add_argument("-o", "--output", default="video.mp4"); r.set_defaults(fn=render)
t = sp.add_parser("thumbnail"); t.add_argument("text"); t.add_argument("-o", "--output", default="thumbnail.jpg")
t.add_argument("--image"); t.add_argument("--bg", default="#101820"); t.add_argument("--accent", default="#FFD400")
t.add_argument("--font"); t.set_defaults(fn=thumbnail)
t.add_argument("--circles", help='JSON list like the storyboard "circles"; text goes on the left')
if __name__ == "__main__":
    a = p.parse_args(); a.fn(a)
