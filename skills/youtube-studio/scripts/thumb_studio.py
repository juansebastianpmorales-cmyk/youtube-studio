"""Thumbnails in the 'studio' look: stage rays, a big 3D planet, the host reacting, huge text.

  python3 thumb_studio.py out.jpg --lines "SATURNO" "FLOTARÍA" "EN EL AGUA" --key FLOTARÍA \
      --planet saturn [--pose shock] [--emoji 🛁] [--bg stage]
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter
import motion as mo, studio, globe3d

W, H = 1280, 720

def make(out, lines, key, planet, pose="shock", emoji=None, bg="stage", hero=None):
    img = studio.background(bg, W, H).convert("RGBA")
    # planet, big, on the right with a soft dark vignette behind the text side
    if planet and planet != "none":   # "none" keeps the answer secret (guess-style Shorts)
        g = globe3d.Globe(planet); size = 470 if globe3d.kind_of(planet) != "saturn" else 350
        pl = g.render(size, spin=0.8, t=0.4, light=(-0.7, 0.4, 0.6))
        img.alpha_composite(pl, (int(W * 0.74 - pl.width / 2), int(H * 0.42 - pl.height / 2)))
    else:
        q = mo.emoji_img(hero or "❓", 330).rotate(8, Image.BICUBIC, expand=True)
        img.alpha_composite(q, (int(W * 0.74 - q.width / 2), int(H * 0.36 - q.height / 2)))
    vig = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(vig).rectangle([0, 0, W * 0.5, H], fill=(20, 10, 20, 120))
    img.alpha_composite(vig.filter(ImageFilter.GaussianBlur(120)))
    # host reacting, bottom right, in front of the planet
    h = studio.Host(W, H, "center", pose, 0, {}, enter=False); h.s = 118; h.cx, h.cy = W * 0.83, H * 0.74
    h.draw(img, 1.3)
    if emoji:
        e = mo.emoji_img(emoji, 150).rotate(-12, Image.BICUBIC, expand=True)
        img.alpha_composite(e, (int(W * 0.53), int(H * 0.06)))
    f_path = studio.BLACK_FONT
    d = ImageDraw.Draw(img); size_ = 130
    while True:
        f = mo.ff(None, size_, f_path)
        if all(d.textlength(l, font=f) <= W * 0.56 for l in lines) and size_ * 1.02 * len(lines) <= H * 0.86: break
        size_ -= 4
    y = (H - size_ * 1.02 * len(lines)) / 2 + size_ * 0.05
    for l in lines:
        x = 40
        for w_ in l.split(" "):
            col = (255, 212, 0) if w_.strip("¿?¡!.,") in key else (255, 255, 255)
            d.text((x + 6, y + 8), w_, font=f, fill=(0, 0, 0, 160), stroke_width=14, stroke_fill=(0, 0, 0, 160))
            d.text((x, y), w_, font=f, fill=col, stroke_width=12, stroke_fill=studio.INK)
            x += d.textlength(w_ + " ", font=f)
        y += size_ * 1.02
    img.convert("RGB").save(out, quality=92)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out"); p.add_argument("--lines", nargs="+", required=True); p.add_argument("--key", nargs="*", default=[])
    p.add_argument("--planet", default="earth"); p.add_argument("--pose", default="shock"); p.add_argument("--emoji"); p.add_argument("--bg", default="stage"); p.add_argument("--hero", help="big emoji instead of a planet (with --planet none)")
    a = p.parse_args()
    make(a.out, a.lines, a.key, a.planet, a.pose, a.emoji, a.bg, a.hero)
