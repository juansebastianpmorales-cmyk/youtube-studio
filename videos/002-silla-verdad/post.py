"""Posproducción: tono + resplandor + polvo + subtítulos. uso: python3 post.py EXR_DIR AUDIO OUT.mp4 FONT [--png DIR]"""
import sys, os, glob, cv2, numpy as np, OpenEXR, subprocess, random
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ProcessPoolExecutor
D, AU, OUT, FONT = sys.argv[1:5]; PNG = sys.argv[6] if len(sys.argv) > 6 else None
cv2.setNumThreads(1); W, H = 1080, 1920; CUTS = [0, 34, 57, 82, 124, 150]
WORDS = [('en', .05, 0), ('este', .16, 0), ('pueblo', .44, 1), ('si', .79, 0), ('mientes', .86, 1), ('en', 1.18, 0), ('esta', 1.29, 0), ('silla', 1.48, 1), ('sales', 1.90, 0), ('volando', 2.23, 1), (None, 2.72, 0),
         ('yo', 2.76, 0), ('dije', 2.93, 0), ('nunca', 3.27, 1), ('miento', 3.61, 1), (None, 4.13, 0)]
def caption(i):
    t = (i+.5)/30; c = [w for w in WORDS if w[1] <= t]
    if not c or c[-1][0] is None: return None
    w, t0, key = c[-1]; age = i-int(np.ceil(t0*30-.5)); f = ImageFont.truetype(FONT, int(92*(1.0 if age > 2 else (.86, 1.07, 1.03)[age]))); f.set_variation_by_axes([900])
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((W/2, 1310+5), w, font=f, anchor='mm', fill=(0, 0, 0, 255), stroke_width=13, stroke_fill=(0, 0, 0, 255)); d.text((W/2, 1310), w, font=f, anchor='mm', fill=(236, 42, 48) if key else (255, 255, 255), stroke_width=11, stroke_fill=(0, 0, 0, 255))
    d.text((W/2, 1310), w, font=f, anchor='mm', fill=(236, 42, 48) if key else (255, 255, 255)); return np.asarray(im).astype('f4')/255
def dust(i):
    k = [n for n in range(5) if CUTS[n] <= i < CUTS[n+1]][0]; r = random.Random(k*11+5); u = i-CUTS[k]; a = np.zeros((H, W), 'f4')
    for n in range(26):
        z = r.uniform(.3, 1)**2; x = r.uniform(-.1, 1.1)*W; y = r.uniform(-.1, 1.1)*H; vx = r.uniform(-1.2, 1.2)*z*2; vy = r.uniform(-1.4, .5)*z*2; s = 1+u*.0035*z; ph = r.uniform(0, 6)
        x = (x-W/2)*s+W/2+vx*u+5*np.sin(u*.09+ph); y = (y-H/2)*s+H/2+vy*u; q = 3+11*z; rot = ph+u*.03; al = r.uniform(.25, .75)*(1-.35*z)
        l = np.zeros((H, W), 'f4') if False else None; b = int(q*3)+4; x0, y0 = int(x)-b, int(y)-b
        if x0 < 0 or y0 < 0 or x0+2*b >= W or y0+2*b >= H: continue
        p = np.array([[b+x-int(x)+q*np.cos(rot+j*np.pi/3)*.9, b+y-int(y)+q*np.sin(rot+j*np.pi/3)] for j in range(6)]); t = np.zeros((2*b, 2*b), 'f4')
        cv2.fillPoly(t, [(p*16).astype('i4')], 1., cv2.LINE_AA, 4) if False else cv2.fillPoly(t, [p.round().astype('i4')], 1.)
        t = cv2.GaussianBlur(t, (0, 0), .8+2.2*abs(z-.45)); a[y0:y0+2*b, x0:x0+2*b] = np.maximum(a[y0:y0+2*b, x0:x0+2*b], t*al)
    return a[..., None]
yy, xx = np.mgrid[0:H, 0:W]; VIG = (1-.26*np.clip(((xx/W-.5)/.75)**2+((yy/H-.5)/.72)**2, 0, 1.2)**1.5)[..., None].astype('f4')
def one(p):
    i = int(os.path.basename(p)[:4]); c = OpenEXR.File(p).channels(); x = (c.get('RGBA') or c.get('RGB')).pixels[..., :3].astype('f4')
    if x.shape[0] != H:
        x = np.log1p(np.clip(x, 0, 60)); x = cv2.resize(x, (W, H), interpolation=cv2.INTER_LANCZOS4); x = np.expm1(x+.35*(x-cv2.GaussianBlur(x, (0, 0), 1.3))).clip(0, 60)
    q = cv2.resize(x, (W//4, H//4), interpolation=cv2.INTER_AREA); br = np.clip(q-1.25, 0, 5); g = sum(w*cv2.GaussianBlur(br, (0, 0), s) for w, s in ((.22, 3), (.14, 9), (.09, 26)))+.03*cv2.GaussianBlur(np.minimum(q, 2), (0, 0), 20)
    x = x+cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC).clip(0)
    x *= np.array([1.03, 1.0, .93], 'f4')*.75*VIG; x = np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14), 0, 1); l = x@np.array([.25, .65, .1], 'f4'); x = np.clip(l[..., None]+(x-l[..., None])*1.12, 0, 1)**(1/2.2)
    x = x+(np.array([1, .97, .9], 'f4')-x)*dust(i)
    if i in (130, 131, 132): x = x+(1-x)*{130: .34, 131: .2, 132: .08}[i]     # destello, como en la referencia
    if i in (64, 65): x = x+(1-x)*{64: .18, 65: .08}[i]
    if 143 <= i <= 149:     # destello en el cielo (suena en 144)
        z = np.sin(np.pi*(i-142.3)/8.5); a = np.radians(8*(i-143)); dx, dy = xx-572, yy-742; u = np.abs(dx*np.cos(a)+dy*np.sin(a)); v = np.abs(-dx*np.sin(a)+dy*np.cos(a)); L = 95*z
        g = np.clip(1.25-((u/L)**.5+(v/L)**.5), 0, .25)*4+.55*np.exp(-(dx**2+dy**2)/(2*(26*z)**2)); x = x+(1-x)*np.clip(g, 0, 1)[..., None].astype('f4')
    k = caption(i)
    if k is not None: x = x*(1-k[..., 3:])+k[..., :3]*k[..., 3:]
    b = (np.clip(x, 0, 1)*255+np.random.default_rng(i).uniform(0, 1, x.shape)).clip(0, 255).astype('uint8')
    if PNG: Image.fromarray(b).save(f'{PNG}/{i:04d}.png', compress_level=1); return None
    return b.tobytes()
if __name__ == '__main__':
    fs = sorted(glob.glob(D+'/*.exr'))
    if PNG: os.makedirs(PNG, exist_ok=True); list(ProcessPoolExecutor(4).map(one, fs)); sys.exit()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-i', AU, '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-t', '5', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    with ProcessPoolExecutor(4) as ex:
        for b in ex.map(one, fs): p.stdin.write(b)
    p.stdin.close(); assert p.wait() == 0
