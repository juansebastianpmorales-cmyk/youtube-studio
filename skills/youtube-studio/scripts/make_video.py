#!/usr/bin/env python3
"""Build a narrated video from a JSON storyboard, plus thumbnails.

  make_video.py render storyboard.json -o out.mp4      # video + out.srt
  make_video.py thumbnail "BIG TEXT" -o thumb.jpg [--image bg.jpg] [--accent "#FFD400"]

Storyboard (JSON):
{
  "format": "short" | "landscape",          # 1080x1920 or 1920x1080 (default landscape)
  "voice": "auto",                           # auto = piper voice if installed, else espeak-ng "es-419";
                                             # or an espeak-ng voice name, or a path to a piper .onnx model
  "speed": 1.0,                              # narration speed factor
  "music": "music.mp3", "music_volume": 0.12, # optional background music
  "style": {"bg": "#101820", "fg": "#FFFFFF", "accent": "#FFD400", "font": "/path/font.ttf"},
  "scenes": [
    {"text": "On-screen text", "narration": "What the voice says", "image": "img.jpg",
     "duration": 4, "bg": "#223344", "title": true}
  ]
}
A scene's length is its narration length + 0.6 s, or "duration" if longer / no narration.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, textwrap, wave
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

def background(W, H, bg, image):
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

PIPER_DEFAULT = os.path.expanduser("~/.local/share/piper/es_MX-ald-medium.onnx")

def tts(text, voice, speed, out_wav):
    if voice == "auto": voice = PIPER_DEFAULT if os.path.exists(PIPER_DEFAULT) else "es-419"
    if voice.endswith(".onnx") and os.path.exists(voice):
        p = subprocess.run([sys.executable, "-m", "piper", "-m", voice, "-f", out_wav,
                            "--length-scale", str(round(1 / speed, 3))], input=text, text=True, capture_output=True)
        if p.returncode == 0: return
        print(f"(piper failed, using espeak-ng) {p.stderr[-300:]}", file=sys.stderr)
        voice = "es-419"
    if not shutil.which("espeak-ng"): sys.exit("no TTS: install espeak-ng (apt-get install espeak-ng) or piper-tts + a voice")
    run(["espeak-ng", "-v", voice, "-s", str(int(165 * speed)), "-w", out_wav, text])

def wav_len(path):
    with wave.open(path) as w: return w.getnframes() / w.getframerate()

def srt_time(t):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"

def render(a):
    sb = json.load(open(a.storyboard))
    base = os.path.dirname(os.path.abspath(a.storyboard))
    rel = lambda p: p if not p or os.path.isabs(p) else os.path.join(base, p)
    W, H = SIZES.get(sb.get("format", "landscape"), SIZES["landscape"])
    st = {"bg": "#101820", "fg": "#FFFFFF", "accent": "#FFD400", "font": None, **sb.get("style", {})}
    voice, speed = rel(sb["voice"]) if str(sb.get("voice", "")).endswith(".onnx") else sb.get("voice", "auto"), sb.get("speed", 1.0)
    tmp = tempfile.mkdtemp(); clips, subs, t = [], [], 0.0
    for i, sc in enumerate(sb["scenes"]):
        img = background(W, H, sc.get("bg", st["bg"]), rel(sc.get("image")))
        if sc.get("text"): draw_text(img, sc["text"], st["fg"], st["accent"], st["font"], sc.get("title", False))
        png = f"{tmp}/s{i}.png"; img.save(png)
        wav = f"{tmp}/s{i}.wav"
        if sc.get("narration"):
            tts(sc["narration"], voice, speed, wav); dur = max(wav_len(wav) + 0.6, sc.get("duration", 0))
        else:
            dur = sc.get("duration", 3); run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono", "-t", str(dur), wav])
        frames = int(dur * 30)
        zoom = f"zoompan=z='min(zoom+0.0006,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps=30"
        clip = f"{tmp}/c{i}.mp4"
        run(["ffmpeg", "-y", "-loop", "1", "-i", png, "-i", wav, "-filter_complex",
             f"[0:v]scale={W*2}:{H*2},{zoom},format=yuv420p[v];[1:a]aresample=44100,apad[a]",
             "-map", "[v]", "-map", "[a]", "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-ac", "2", clip])
        clips.append(clip)
        if sc.get("narration"): subs.append((t, t + dur - 0.3, sc["narration"]))
        t += dur
    lst = f"{tmp}/list.txt"; open(lst, "w").write("".join(f"file '{c}'\n" for c in clips))
    joined = f"{tmp}/joined.mp4"; run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    music = rel(sb.get("music"))
    if music and os.path.exists(music):
        vol = sb.get("music_volume", 0.12)
        run(["ffmpeg", "-y", "-i", joined, "-stream_loop", "-1", "-i", music, "-filter_complex",
             f"[1:a]volume={vol},afade=t=out:st={max(0, t-2):.2f}:d=2[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", a.output])
    else:
        shutil.move(joined, a.output)
    srt = os.path.splitext(a.output)[0] + ".srt"
    open(srt, "w").write("".join(f"{n}\n{srt_time(s)} --> {srt_time(e)}\n{txt}\n\n" for n, (s, e, txt) in enumerate(subs, 1)))
    shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps({"video": a.output, "subtitles": srt, "seconds": round(t, 1), "size": f"{W}x{H}"}))

def thumbnail(a):
    W, H = 1280, 720
    img = background(W, H, a.bg, a.image)
    if a.image: img = img.filter(ImageFilter.GaussianBlur(1))
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 24, W, H], fill=hex2rgb(a.accent))
    draw_text(img, a.text.upper(), "#FFFFFF", a.accent, a.font, title=True, scale=1.6)
    img.save(a.output, quality=92)
    print(json.dumps({"thumbnail": a.output, "size": f"{W}x{H}"}))

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sp = p.add_subparsers(dest="cmd", required=True)
r = sp.add_parser("render"); r.add_argument("storyboard"); r.add_argument("-o", "--output", default="video.mp4"); r.set_defaults(fn=render)
t = sp.add_parser("thumbnail"); t.add_argument("text"); t.add_argument("-o", "--output", default="thumbnail.jpg")
t.add_argument("--image"); t.add_argument("--bg", default="#101820"); t.add_argument("--accent", default="#FFD400")
t.add_argument("--font"); t.set_defaults(fn=thumbnail)
a = p.parse_args(); a.fn(a)
