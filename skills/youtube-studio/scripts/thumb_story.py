"""Thumbnail for a "story" look video: a 1280x720 3D frame of one scene + huge text, no presenter.

  thumb_story.py storyboard.json out.jpg --scene 4 --at 0.5 --lines "SOBREVIVIÓ" "3 BARCOS" --key BARCOS
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import story3d, studio

def make(sb_path, out, scene, at, lines, key):
    sb = json.load(open(sb_path)); sc = sb["scenes"][scene]; sp = dict(sc.get("story", {"set": "field"}))
    sp.pop("label", None); sp.pop("big", None)
    if sp.get("dist"): sp["dist"] = float(sp["dist"]) * 0.8      # landscape: a bit closer
    W, H = 1280, 720
    st = story3d.Story(sp, W, H, 0, 6.0, 30, seed=scene)
    c = st.focus(); dist = float(sp.get("dist", 5.0))
    sp["look"] = [float(c[0]) - dist * 0.32, float(c[1]), float(c[2])]     # subject on the right, text on the left
    st = story3d.Story(sp, W, H, 0, 6.0, 30, seed=scene)
    img = st.render(6.0 * at).convert("RGBA")
    # darken the left side for the text
    g = np.linspace(1, 0, W)[None, :, None] ** 1.4
    shade = Image.fromarray((np.dstack([np.zeros((H, W, 3)), np.repeat(g * 190, H, 0)])).astype(np.uint8), "RGBA")
    img.alpha_composite(shade)
    d = ImageDraw.Draw(img); font = studio.BLACK_FONT[0]
    size = 150
    while size > 40:
        f = ImageFont.truetype(font, size)
        if max(d.textlength(l, font=f) for l in lines) < W * 0.62 and size * 1.05 * len(lines) < H * 0.8: break
        size -= 6
    y = (H - size * 1.05 * len(lines)) / 2
    for l in lines:
        x = 50
        for wd in l.split(" "):
            col = (255, 212, 0) if key and key.upper() in wd.upper() else (255, 255, 255)
            d.text((x, y), wd, font=f, fill=col, stroke_width=max(4, size // 14), stroke_fill=(20, 16, 28))
            x += d.textlength(wd + " ", font=f)
        y += size * 1.05
    img.convert("RGB").save(out, quality=92)
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("storyboard"); ap.add_argument("out")
    ap.add_argument("--scene", type=int, default=0); ap.add_argument("--at", type=float, default=0.5)
    ap.add_argument("--lines", nargs="+", required=True); ap.add_argument("--key", default="")
    a = ap.parse_args(); print(make(a.storyboard, a.out, a.scene, a.at, a.lines, a.key))
