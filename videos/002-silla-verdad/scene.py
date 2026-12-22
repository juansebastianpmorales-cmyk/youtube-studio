"""La silla de la verdad: 5 s, 150 frames, 1080x1920@30. Escena 3D procedural (bpy + Cycles).
uso: python3 scene.py OUTDIR [--frames 0-149|0,20,40] [--scale 100] [--spp 24]"""
import bpy, math, random, sys, os, argparse, time
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--frames', default='0-149'); ap.add_argument('--scale', type=int, default=100)
ap.add_argument('--spp', type=int, default=24); ap.add_argument('--font', required=True); ap.add_argument('--threads', type=int, default=0)
A = ap.parse_args(); A.out = os.path.abspath(A.out); T = A.out + '/tex'; os.makedirs(T, exist_ok=True)
rnd = random.Random(7); nr = np.random.default_rng(7)
SHOTS = [(0, 34), (34, 57), (57, 82), (82, 124), (124, 150)]   # cortes sobre la voz
R = math.radians; sin = math.sin; pi = math.pi
def cl(x, a=0., b=1.): return max(a, min(b, x))
def ease(x): x = cl(x); return x*x*(3-2*x)
def out(x): x = cl(x); return 1-(1-x)**3
def lerp(a, b, t): return a+(b-a)*t
def spring(t, f=2.6, d=5.): return math.exp(-d*t)*math.cos(2*pi*f*t) if t >= 0 else 0

# ---------- texturas ----------
def F(s, w=900):
    f = ImageFont.truetype(A.font, s); f.set_variation_by_axes([w]); return f
def noise(w, h, c):
    n = Image.fromarray((nr.random((max(2, h//c), max(2, w//c)))*255).astype('uint8')).resize((w, h), Image.BICUBIC); return np.asarray(n)/255.
def save(im, n): p = f'{T}/{n}_{os.getpid()}.png'; im.save(p); return p
def tex_wall():
    im = Image.new('RGB', (512, 512), (92, 190, 178)); d = ImageDraw.Draw(im)
    for x in range(0, 512, 128): d.rectangle([x, 0, x+63, 511], fill=(122, 208, 194))
    def stache(cx, cy, s, c):
        for k in (-1, 1):
            d.polygon([(cx, cy-s*.3), (cx+k*s*.45, cy-s*.5), (cx+k*s*.85, cy-s*.1), (cx+k*s*1.25, cy-s*.55), (cx+k*s*1.05, cy+s*.3), (cx+k*s*.6, cy+s*.5), (cx, cy+s*.15)], fill=c)
    for j in range(4):
        for i in range(4):
            stache(i*128+(96 if j % 2 else 32), j*128+64, 27, (238, 120, 84) if (i+j) % 2 else (250, 214, 120))
    return save(im, 'wall')
def tex_floor():
    a = np.zeros((1024, 1024, 3))
    for j in range(4):
        for i in range(4):
            c = np.array([236, 214, 178]) if (i+j) % 2 else np.array([150, 62, 48])
            n = .55*noise(256, 256, 40)+.3*noise(256, 256, 12)+.15*noise(256, 256, 3)
            t = c*(.68+.5*n)[..., None]; v = np.abs(noise(256, 256, 50)-.5) < .012; t[v] *= .8
            t[:3] *= .45; t[:, :3] *= .45; a[j*256:j*256+256, i*256:i*256+256] = t
    return save(Image.fromarray(a.clip(0, 255).astype('uint8')), 'floor')
def tex_wood(c, n):
    g = noise(512, 512, 90); y = np.arange(512)[:, None]/512
    r = .5+.5*np.sin(y*70+g*9)+.4*noise(512, 512, 5)
    return save(Image.fromarray((np.array(c)*(.72+.26*r)[..., None]).clip(0, 255).astype('uint8')), n)
def sign(lines, n, size, bg, border):
    im = Image.new('RGB', size, bg); d = ImageDraw.Draw(im); w, h = size
    d.rectangle([14, 14, w-15, h-15], outline=border, width=10)
    for t, s, c, y in lines: d.text((w/2, y), t, font=F(s), fill=c, anchor='mm')
    return save(im, n)
def tex_sky():
    h = 1024; y = np.linspace(0, 1, h)[:, None, None]
    a = np.repeat(np.array([70, 160, 245])*(1-y)+np.array([150, 215, 255])*y, h, 1)
    m = np.clip((.6*noise(h, h, 170)+.3*noise(h, h, 60)+.1*noise(h, h, 20)-.52)*6, 0, 1)[..., None]
    return save(Image.fromarray((a*(1-m)+255*m).astype('uint8')), 'sky')
DK = (38, 24, 26, 255); WH = (255, 255, 255, 255)
def face(kind, n, brow=DK, freckles=False, stache=False, blush=(240, 90, 80, 90)):
    im = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0)); d = ImageDraw.Draw(im); L, Rr, ey = 310, 714, 400
    def eye(x, w=52, h=84, px=0, py=0, big=False):
        if big:
            d.ellipse([x-w, ey-h, x+w, ey+h], fill=WH, outline=DK, width=14); d.ellipse([x-22+px, ey-26+py, x+22+px, ey+26+py], fill=DK)
        else:
            d.ellipse([x-w+px, ey-h, x+w+px, ey+h], fill=DK); d.ellipse([x-w*.55+px, ey-h*.65, x+w*.15+px, ey-h*.1], fill=WH)
    def brows(li, ri, y=250, w=30):
        d.line([(L-85, y+li[0]), (L+85, y+li[1])], fill=brow, width=w); d.line([(Rr-85, y+ri[0]), (Rr+85, y+ri[1])], fill=brow, width=w)
    def closed(up=True):
        for x in (L, Rr): d.arc([x-80, ey-(20 if up else 100), x+80, ey+(110 if up else 40)], 190 if up else 10, 350 if up else 170, fill=DK, width=26)
    def mouth(w, h, y=690, teeth=True, cx=512):
        d.chord([cx-w, y-h, cx+w, y+h], 0, 180, fill=(120, 26, 34, 255), outline=DK, width=14)
        if teeth: d.chord([cx-w+16, y-h*.42, cx+w-16, y+h*.42], 0, 180, fill=WH)
        elif h > 60: d.ellipse([cx-w*.5, y+h*.45, cx+w*.5, y+h*.93], fill=(235, 90, 95, 255))
    if kind == 'grin': eye(L); eye(Rr); brows((10, -20), (-20, 10)); mouth(170, 150, 620)
    if kind == 'talkA': eye(L); eye(Rr); brows((0, -25), (-25, 0), 240); mouth(120, 150, 620, False)
    if kind == 'talkB': eye(L); eye(Rr); brows((0, -15), (-15, 0)); d.ellipse([462, 640, 562, 730], fill=(120, 26, 34, 255), outline=DK, width=14)
    if kind == 'nervous':
        eye(L, 80, 100, 30, 0, True); eye(Rr, 80, 100, 30, 0, True); brows((20, -30), (-30, 20), 235)
        pts = [(350+i*36, 690+(22 if i % 2 else -22)) for i in range(10)]; d.line(pts, fill=DK, width=24, joint='curve')
    if kind == 'panic':
        eye(L, 100, 125, 0, 0, True); eye(Rr, 100, 125, 0, 0, True); brows((25, -45), (-45, 25), 195)
        d.ellipse([382, 590, 642, 880], fill=(120, 26, 34, 255), outline=DK, width=16); d.ellipse([442, 760, 582, 860], fill=(235, 90, 95, 255))
    if kind == 'smug':
        eye(L); eye(Rr)
        im2 = Image.new('RGBA', im.size, (0, 0, 0, 0)); im.paste(im2, (0, 300), None) if False else None
        for x in (L, Rr): d.rectangle([x-90, ey-100, x+90, ey-28], fill=(0, 0, 0, 0)); d.line([(x-72, ey-26), (x+72, ey-26)], fill=DK, width=24)
        brows((5, 15), (-45, -15), 255); d.arc([400, 560, 680, 740], 15, 130, fill=DK, width=26)
    if kind == 'proudA': closed(); brows((0, -25), (-25, 0), 255); mouth(130, 130, 620, True)
    if kind == 'proudB': closed(); brows((0, -25), (-25, 0), 255); d.ellipse([452, 620, 572, 730], fill=(120, 26, 34, 255), outline=DK, width=14)
    if kind == 'calm': eye(L, 40, 58); eye(Rr, 40, 58); brows((0, 0), (0, 0), 275, 44)
    if kind == 'up': eye(L, 74, 88, 0, -46, True); eye(Rr, 74, 88, 0, -46, True); brows((0, -20), (-20, 0), 215, 44)
    if kind == 'shut': closed(False); brows((0, 0), (0, 0), 275, 44)
    if kind in ('nervous', 'panic'):
        d.polygon([(880, 270), (846, 350), (914, 350)], fill=(120, 205, 255, 255)); d.ellipse([842, 315, 918, 395], fill=(120, 205, 255, 255))
    if not stache:
        bl = Image.new('RGBA', im.size, (0, 0, 0, 0)); b = ImageDraw.Draw(bl)
        for x in (190, 834): b.ellipse([x-75, 520, x+75, 620], fill=blush)
        im = Image.alpha_composite(bl.filter(ImageFilter.GaussianBlur(14)), im); d = ImageDraw.Draw(im)
    if freckles:
        for x, y in ((170, 540), (215, 580), (240, 530), (800, 540), (845, 580), (775, 585)): d.ellipse([x-12, y-12, x+12, y+12], fill=(170, 84, 46, 255))
    return save(im, n)

# ---------- materiales ----------
def lin(c): return tuple(((x/255)/12.92 if x/255 <= .04045 else ((x/255+.055)/1.055)**2.4) for x in c[:3])+(1,)
_m = {}
def mat(c, rough=.45, metal=0., emit=0., tex=None, alpha=False, coat=0., scale=None, bump=0.):
    k = (tuple(c), rough, metal, emit, tex, alpha, coat, scale, bump)
    if k in _m: return _m[k]
    m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(c); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(tex); nt.links.new(t.outputs[0], b.inputs['Base Color'])
        if scale:
            tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
            nt.links.new(tc.outputs['UV'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
        if alpha: nt.links.new(t.outputs[1], b.inputs['Alpha']); t.extension = 'CLIP'
        if emit: nt.links.new(t.outputs[0], b.inputs['Emission Color'])
    elif emit: b.inputs['Emission Color'].default_value = lin(c)
    b.inputs['Emission Strength'].default_value = emit
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 60; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        nt.links.new(n.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    _m[k] = m; return m
def soft(c, strength, emit):   # humo / halo: opaco al centro, transparente al borde
    m = bpy.data.materials.new('s'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new
    o = N('ShaderNodeOutputMaterial'); mx = N('ShaderNodeMixShader'); tr = N('ShaderNodeBsdfTransparent'); df = N('ShaderNodeEmission' if emit else 'ShaderNodeBsdfDiffuse')
    df.inputs['Color'].default_value = lin(c); lw = N('ShaderNodeLayerWeight'); inv = N('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2; mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = strength; oi = N('ShaderNodeObjectInfo')
    m2 = N('ShaderNodeMath'); m2.operation = 'MULTIPLY'
    lk = nt.links.new; lk(lw.outputs['Facing'], inv.inputs[1]); lk(inv.outputs[0], pw.inputs[0]); lk(pw.outputs[0], mu.inputs[0]); lk(mu.outputs[0], m2.inputs[0]); lk(oi.outputs['Alpha'], m2.inputs[1])
    lk(m2.outputs[0], mx.inputs[0]); lk(tr.outputs[0], mx.inputs[1]); lk(df.outputs[0], mx.inputs[2]); lk(mx.outputs[0], o.inputs[0]); return m

# ---------- geometría ----------
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = sc.collection
def link(o, par=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    col.objects.link(o); o.parent = par; o.location = loc; o.rotation_euler = rot; return o
def empty(par=None, loc=(0, 0, 0)): return link(bpy.data.objects.new('e', None), par, loc)
def fin(o, m, smooth=True):
    o.data.materials.append(m)
    if smooth: o.data.polygons.foreach_set('use_smooth', [True]*len(o.data.polygons))
    return o
def box(s, m, par=None, loc=(0, 0, 0), rot=(0, 0, 0), bev=.05, seg=4, taper=1.):
    x, y, z = (v/2 for v in s); t = taper
    v = [(-x*t, -y*t, -z), (x*t, -y*t, -z), (x*t, y*t, -z), (-x*t, y*t, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    fs = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new('b'); me.from_pydata(v, [], fs); uv = me.uv_layers.new()
    for p in me.polygons:
        for k, l in enumerate(p.loop_indices): uv.data[l].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][k]
    o = link(bpy.data.objects.new('b', me), par, loc, rot); fin(o, m, bev > 0)
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = min(bev, min(s)*.49); b.segments = seg; b.limit_method = 'NONE'; o.modifiers.new('n', 'WEIGHTED_NORMAL')
    return o
def plane(w, h, m, par=None, loc=(0, 0, 0), rot=(0, 0, 0)):   # mira a -Y, u=x v=z
    me = bpy.data.meshes.new('p'); me.from_pydata([(-w/2, 0, -h/2), (w/2, 0, -h/2), (w/2, 0, h/2), (-w/2, 0, h/2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for l, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[l].uv = c
    return fin(link(bpy.data.objects.new('p', me), par, loc, rot), m, False)
def ball(r, m, par=None, loc=(0, 0, 0), sc_=(1, 1, 1), rot=(0, 0, 0), sub=3):
    import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); me = bpy.data.meshes.new('s'); bm.to_mesh(me)
    o = fin(link(bpy.data.objects.new('s', me), par, loc, rot), m); o.scale = sc_; return o
def lathe(prof, m, par=None, loc=(0, 0, 0), rot=(0, 0, 0), n=40, smooth=True):
    v = []; f = []
    for r, z in prof: v += [(r*math.cos(2*pi*i/n), r*sin(2*pi*i/n), z) for i in range(n)]
    for j in range(len(prof)-1): f += [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for i in range(n)]
    me = bpy.data.meshes.new('l'); me.from_pydata(v, [], f); o = fin(link(bpy.data.objects.new('l', me), par, loc, rot), m, smooth)
    if smooth: e = o.modifiers.new('e', 'EDGE_SPLIT'); e.split_angle = R(40)
    return o
def cyl(r, h, m, par=None, loc=(0, 0, 0), rot=(0, 0, 0), b=.015, n=40):
    b = min(b, r*.4, h*.4); return lathe([(0.0001, 0), (r-b, 0), (r, b), (r, h-b), (r-b, h), (.0001, h)], m, par, loc, rot, n)
def tube(pts, r, m, par=None, loc=(0, 0, 0)):
    c = bpy.data.curves.new('c', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 4; s = c.splines.new('POLY'); s.points.add(len(pts)-1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    s.use_smooth = True; c.materials.append(m); return link(bpy.data.objects.new('c', c), par, loc)

# ---------- decorado ----------
CEIL = 4.25; CX, CY = 0., 1.0; HO = .72
W1 = tex_wood((205, 140, 84), 'w1'); W2 = tex_wood((120, 62, 38), 'w2'); woodL = mat((0, 0, 0), .5, tex=W1); woodD = mat((0, 0, 0), .38, tex=W2, coat=.3)
gold = mat((236, 178, 70), .25, 1.); chrome = mat((225, 228, 235), .13, 1.); red = mat((206, 28, 34), .3, coat=.5); white = mat((240, 234, 224), .5); cream = mat((242, 226, 196), .6)
plane(12, 9, mat((0, 0, 0), .24, tex=tex_floor(), scale=(3, 2.25, 1)), loc=(0, -.5, 0), rot=(R(-90), 0, 0))
plane(9, CEIL-1.2, mat((0, 0, 0), .7, tex=tex_wall(), scale=(5, 1.7, 1)), loc=(0, 3, 1.2+(CEIL-1.2)/2))
for s in (-1, 1):
    plane(9, CEIL-1.2, mat((0, 0, 0), .7, tex=f'{T}/wall_{os.getpid()}.png', scale=(5, 1.7, 1)), loc=(s*4, -1.4, 1.2+(CEIL-1.2)/2), rot=(0, 0, -s*R(90)))
    box((.08, 9, 1.2), cream, loc=(s*3.98, -1.4, .6), bev=.01)
for i in range(16): box((.52, .07, 1.16), cream, loc=(-3.9+i*.52, 2.97, .6), bev=.03)
box((9, .16, .1), woodD, loc=(0, 2.95, 1.22), bev=.03); box((9, .12, .18), woodD, loc=(0, 2.95, .09), bev=.03); box((9, .2, .16), cream, loc=(0, 2.93, CEIL-.08), bev=.05)
cm = mat((214, 200, 172), .85)
for x0, x1, y0, y1 in ((-4, CX-HO, -2.6, 3), (CX+HO, 4, -2.6, 3), (CX-HO, CX+HO, -2.6, CY-HO), (CX-HO, CX+HO, CY+HO, 3)):
    box((x1-x0, y1-y0, .16), cm, loc=((x0+x1)/2, (y0+y1)/2, CEIL+.08), bev=0)
for i in range(18):    # borde astillado del hueco
    a = 2*pi*i/18+rnd.uniform(-.1, .1); q = HO/max(abs(math.cos(a)), abs(sin(a)))
    box((rnd.uniform(.1, .2), rnd.uniform(.25, .45), .07), woodL if i % 3 else cm, loc=(CX+q*math.cos(a), CY+q*sin(a), CEIL+rnd.uniform(-.02, .06)), rot=(rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), a+pi/2+rnd.uniform(-.4, .4)+pi/2), bev=.012, seg=2)
sky = plane(90, 90, mat((0, 0, 0), 1, emit=1.25, tex=tex_sky()), loc=(0, 25, 40), rot=(R(55), 0, 0))
# parches de otros mentirosos en el techo
def patch(x, y, r):
    for k in (-1, 0, 1): box((1.1, .24, .05), woodL, loc=(x+k*.06, y+k*.27, CEIL-.03), rot=(0, 0, r+k*.09), bev=.012, seg=2)
patch(-2.3, .6, .3); patch(2.5, 1.5, -.35); patch(1.9, -1.2, .15); patch(-1.7, -2.0, -.2)
# espejo, letreros, estantes
box((1.75, .1, 1.95), gold, loc=(0, 2.96, 2.33), bev=.045); box((1.52, .1, 1.72), mat((170, 215, 225), .06, .9), loc=(0, 2.93, 2.33), bev=.02)
for s in (-1, 1):
    for z in (1.65, 2.33, 3.0): ball(.085, mat((255, 226, 170), .4, emit=5), loc=(s*.815, 2.86, z), sub=2)
box((3.1, .12, .62), woodD, loc=(0, 2.93, 3.78), bev=.05)
plane(2.95, .5, mat((0, 0, 0), .5, tex=sign([('BARBERÍA LA VERDAD', 86, (255, 236, 190), 100)], 'sg', (1180, 200), (164, 30, 34), (250, 196, 84))), loc=(0, 2.865, 3.78))
def frame(w, h, t, x, z, ry=0):
    g = empty(None, (x, 2.93, z)); g.rotation_euler[1] = ry; box((w+.14, .08, h+.14), woodD, g, bev=.03); plane(w, h, mat((0, 0, 0), .5, tex=t), g, (0, -.045, 0))
frame(1.05, 1.3, sign([('DÍAS SIN', 84, (40, 40, 50), 95), ('MENTIROSOS', 66, (40, 40, 50), 180), ('0', 330, (214, 34, 38), 395)], 'd', (500, 620), (250, 240, 214), (40, 40, 50)), 1.85, 2.45, .035)
frame(1.05, 1.3, sign([('NO', 200, (255, 240, 200), 150), ('MENTIR', 104, (255, 240, 200), 300), ('EN LA SILLA', 66, (255, 206, 80), 400), ('GRACIAS', 50, (255, 240, 200), 500)], 'n', (500, 620), (36, 78, 140), (255, 206, 80)), -1.85, 2.45, -.03)
def bottle(x, y, z, c, h=.3):
    lathe([(.0001, 0), (.075, 0), (.08, .02), (.08, h*.6), (.03, h*.8), (.03, h), (.0001, h)], mat(c, .12, coat=1), loc=(x, y, z)); cyl(.04, .07, gold, loc=(x, y, z+h-.01))
for s in (-1, 1):
    box((1.9, .55, .09), woodD, loc=(s*2.55, 2.62, 1.18), bev=.025); box((1.8, .5, 1.0), woodD, loc=(s*2.55, 2.68, .62), bev=.03)
    for k in (-1, 0, 1): box((.54, .04, .8), mat((236, 178, 70), .5) if 0 else woodL, loc=(s*2.55+k*.58, 2.41, .62), bev=.02); ball(.035, gold, loc=(s*2.55+k*.58+.18, 2.37, .7), sub=2)
    for k, c in enumerate([(240, 96, 60), (60, 160, 230), (250, 200, 60), (120, 200, 90), (190, 90, 210)]): bottle(s*2.55-.7+k*.32+rnd.uniform(-.04, .04), 2.55, 1.225, c, .26+.07*(k*3 % 4))
# poste de barbero
pole = empty(None, (-3.25, 2.1, 0)); pm = Image.new('RGB', (256, 256), (245, 245, 245)); pd = ImageDraw.Draw(pm)
cyl(.2, .5, gold, pole); cyl(.2, .14, gold, pole, (0, 0, 2.1)); ball(.17, mat((255, 240, 210), .3, emit=2.5), pole, (0, 0, 2.38)); cyl(.12, 1.65, white, pole, (0, 0, .48))
stripe = empty(pole)
for c, ph in (((214, 30, 36), 0), ((36, 90, 200), pi)):
    tube([(.108*math.cos(ph+t*.22), .108*sin(ph+t*.22), .52+t*1.56/90) for t in range(91)], .042, mat(c, .25, coat=.6), stripe)
# lámpara de techo y silla de espera
# ---------- silla ----------
chair = empty(None, (CX, CY, 0)); lathe([(.0001, 0), (.62, 0), (.64, .05), (.5, .1), (.2, .15), (.16, .3), (.0001, .3)], chrome, chair)
post = cyl(.09, 1., chrome, chair, (0, 0, .2), b=.01); coil = tube([(.17*math.cos(t*.42), .17*sin(t*.42), t/150) for t in range(151)], .032, mat((240, 190, 60), .22, 1.), chair, (0, 0, .2))
seat = empty(chair, (0, 0, .78))
box((1.12, .98, .12), gold, seat, (0, 0, -.13), bev=.05); box((1.04, .95, .24), red, seat, (0, -.02, 0), bev=.1, seg=6)
box((1.06, .14, 1.18), gold, seat, (0, .53, .68), (R(-8), 0, 0), bev=.06)
for k in range(3): box((.96, .18, .34), red, seat, (0, .44+.05*k, .32+k*.355), (R(-8), 0, 0), bev=.085, seg=6)
box((.56, .2, .28), red, seat, (0, .62, 1.42), (R(-8), 0, 0), bev=.09, seg=6); box((.1, .06, .3), chrome, seat, (0, .66, 1.24), bev=.02)
for s in (-1, 1):
    box((.17, .84, .12), red, seat, (s*.6, -.02, .42), bev=.055, seg=5); box((.08, .1, .42), gold, seat, (s*.6, -.3, .2), bev=.03); box((.08, .1, .42), gold, seat, (s*.6, .3, .2), bev=.03)
box((.8, .34, .07), chrome, seat, (0, -.86, -.55), (R(18), 0, 0), bev=.03); 
for s in (-1, 1): box((.06, .07, .62), chrome, seat, (s*.32, -.68, -.33), (R(-28), 0, 0), bev=.02)
tube([(.42, .6, .9), (.6, .66, 1.25), (.62, .66, 1.8)], .028, chrome, seat); cyl(.15, .07, gold, seat, (.62, .66, 1.8))
dome = {}
for n, c, e in (('g', (70, 220, 110), 1.6), ('r', (255, 22, 16), 9)): dome[n] = lathe([(.125, 0), (.125, .1), (.1, .17), (.055, .21), (.0001, .225)], mat(c, .2, emit=e), seat, (.62, .66, 1.865))
halo = ball(.42, soft((255, 40, 25), .5, True), seat, (.62, .66, 1.96))
lever = empty(chair, (.42, -.05, .5)); tube([(0, 0, 0), (.32, 0, .04), (.5, 0, .2)], .03, chrome, lever); ball(.075, mat((30, 30, 34), .3), lever, (.5, 0, .22))

# ---------- personajes ----------
class Char:
    def __init__(s, skin, top, pants, shoe, faces, fk={}, sleeve=None, k=1.):
        sk = mat(skin, .5); tp = mat(top, .7, bump=.06); pt = mat(pants, .75, bump=.08); sh = mat(shoe, .4); sl = mat(sleeve or top, .7, bump=.06); s.skin = sk
        s.root = empty(); s.root.scale = (k,)*3; s.hip = empty(s.root, (0, 0, .86)); s.neck = empty(s.hip, (0, 0, .92))
        s.torso = box((.88, .46, .92), tp, s.hip, (0, 0, .46), bev=.075, taper=.94)
        s.head = empty(s.neck, (0, 0, .33)); box((.68, .62, .64), sk, s.head, bev=.13, seg=7); cyl(.15, .12, sk, s.neck, (0, 0, -.04))
        s.faces = {f: plane(.62, .62, mat((0, 0, 0), .95, tex=face(f, f'{id(s)}{f}', **fk), alpha=True), s.head, (0, -.3125, -.01)) for f in faces}
        for f in s.faces.values(): f.visible_shadow = False
        s.sh = {}; s.el = {}; s.hp = {}; s.kn = {}; s.hand = {}
        for d in (-1, 1):
            a = s.sh[d] = empty(s.hip, (d*.6, 0, .8)); box((.31, .36, .52), sl, a, (0, 0, -.16), bev=.075)
            e = s.el[d] = empty(a, (0, 0, -.4)); box((.28, .32, .42), sl if sleeve else sk, e, (0, 0, -.13), bev=.07)
            s.hand[d] = h = empty(e, (0, 0, -.36)); box((.25, .29, .2), sk, h, (0, 0, -.03), bev=.07); box((.09, .12, .17), sk, h, (-d*.13, -.08, -.02), bev=.035)
            l = s.hp[d] = empty(s.root, (d*.225, 0, .84)); box((.41, .43, .5), pt, l, (0, 0, -.19), bev=.06)
            q = s.kn[d] = empty(l, (0, 0, -.42)); box((.39, .41, .36), pt, q, (0, 0, -.14), bev=.05); box((.42, .56, .17), sh, q, (0, -.07, -.345), bev=.06); box((.43, .58, .05), white, q, (0, -.07, -.415), bev=.02)
    def pose(s, loc=(0, 0, 0), rot=(0, 0, 0), sq=1., sit=False, torso=(0, 0, 0), head=(0, 0, 0), arm=((0, 0), (0, 0)), elbow=(0, 0), legs=None, face=None, k=1., vis=True):
        """arm[i]=(adelante, abre) grados, i: 0 izq pantalla, 1 der"""
        s.root.location = loc; s.root.rotation_euler = [R(a) for a in rot]; s.root.scale = (k/math.sqrt(sq), k/math.sqrt(sq), k*sq)
        s.hip.rotation_euler = [R(a) for a in torso]; s.neck.rotation_euler = [R(a) for a in head]
        for i, d in enumerate((-1, 1)):
            s.sh[d].rotation_euler = (R(-arm[i][0]), R(-d*arm[i][1]), 0); s.el[d].rotation_euler = (R(-elbow[i]), 0, 0)
            a, b = (legs or (((88, 82), (88, 82)) if sit else ((0, 0), (0, 0))))[i]
            s.hp[d].rotation_euler = (R(-a), 0, 0); s.kn[d].rotation_euler = (R(b), 0, 0)
        for n, o in s.faces.items(): o.hide_render = (n != face) or not vis
        s.vis = vis
SEATZ = .78+.12-.84+.2   # raíz de un personaje sentado
kid = Char((250, 190, 140), (112, 62, 196), (40, 60, 110), (250, 200, 50), ['smug', 'proudA', 'proudB', 'panic', 'grin'], dict(freckles=True, brow=(196, 84, 24, 255)), sleeve=(112, 62, 196))
curl = mat((226, 98, 28), .5)
for i in range(60):
    a = rnd.uniform(0, 2*pi); z = rnd.uniform(-.16, .3); 
    if sin(a) < -.35 and z < .2: continue
    ball(rnd.uniform(.085, .13), curl, kid.head, (math.cos(a)*.35, sin(a)*.32+.02, z), sub=2)
st = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); ImageDraw.Draw(st).polygon([(256+(220 if i % 2 == 0 else 95)*sin(i*pi/5), 256-(220 if i % 2 == 0 else 95)*math.cos(i*pi/5)) for i in range(10)], fill=(255, 206, 60, 255))
plane(.42, .42, mat((0, 0, 0), .6, tex=save(st, 'star'), alpha=True), kid.hip, (0, -.236, .5)); box((.7, .3, .2), mat((92, 48, 168), .7), kid.hip, (0, .16, .92), bev=.09)
for d in (-1, 1): tube([(d*.1, -.24, .88), (d*.11, -.26, .68)], .014, white, kid.hip)
def make_cap(par, loc):
    g = empty(par, loc); m = mat((30, 176, 214), .6, bump=.05); lathe([(.375, 0), (.385, .06), (.36, .17), (.28, .27), (.14, .325), (.0001, .335)], m, g); ball(.045, mat((255, 206, 60), .5), g, (0, 0, .335), sub=2)
    box((.5, .36, .045), mat((255, 206, 60), .6), g, (0, -.45, .04), (R(8), 0, 0), bev=.02); lathe([(.392, .0), (.392, .055)], mat((255, 206, 60), .6), g); return g
cap = make_cap(kid.head, (0, .01, .2)); cap2 = make_cap(None, (0, 0, -9))
cli = Char((244, 176, 128), (44, 92, 190), (34, 60, 130), (70, 38, 26), ['grin', 'talkA', 'talkB', 'nervous', 'panic'], dict(brow=(150, 96, 20, 255)), sleeve=(44, 92, 190))
bl = mat((248, 200, 72), .4)
box((.74, .56, .2), bl, cli.head, (0, .07, .31), bev=.09); box((.76, .2, .5), bl, cli.head, (0, .25, .1), bev=.08)
for i in range(6): ball(.15, bl, cli.head, (-.27+i*.108, -.19+.02*i, .4+.05*sin(i*.7)), (1, 1.5, .95), (R(-20), 0, R(12)))
box((.3, .03, .5), white, cli.hip, (0, -.225, .67), bev=.012); box((.12, .04, .5), mat((250, 150, 30), .5), cli.hip, (0, -.245, .6), bev=.02); box((.15, .06, .11), mat((250, 150, 30), .5), cli.hip, (0, -.25, .87), bev=.03)
for d in (-1, 1): box((.14, .05, .62), mat((30, 68, 150), .7), cli.hip, (d*.19, -.225, .62), (0, R(d*13), 0), bev=.02)
bar = Char((196, 122, 78), (246, 240, 228), (52, 44, 50), (30, 26, 28), ['calm', 'up', 'shut'], dict(stache=True, brow=(28, 18, 18, 255)))
blk = mat((34, 22, 24), .42)
for d in (-1, 1):
    ball(.13, blk, bar.head, (d*.11, -.345, -.13), (1.25, .55, .72), (0, R(d*14), 0)); ball(.1, blk, bar.head, (d*.27, -.33, -.13), (1.15, .5, .5), (0, R(-d*24), 0)); ball(.055, blk, bar.head, (d*.375, -.31, -.05), (.8, .7, 1.2))
    box((.1, .34, .24), blk, bar.head, (d*.325, .1, 0), bev=.04)
    box((.33, .38, .07), mat((206, 28, 34), .5), bar.sh[d], (0, 0, -.3), bev=.03)
ball(.075, bar.skin, bar.head, (0, -.35, .0))
apr = mat((22, 128, 128), .7, bump=.08); box((.72, .05, .86), apr, bar.hip, (0, -.235, .3), bev=.02); box((.4, .03, .22), mat((16, 100, 102), .7), bar.hip, (0, -.265, .2), bev=.015)
box((.05, .02, .24), chrome, bar.hip, (.08, -.27, .36), bev=.008); box((.13, .1, .12), mat((206, 28, 34), .5), bar.hip, (.0, -.26, .86), bev=.04)
for d in (-1, 1): box((.2, .08, .16), mat((206, 28, 34), .5), bar.hip, (d*.14, -.25, .86), (0, R(d*12), 0), bev=.05)
scis = [empty(bar.hand[-1], (0, -.06, -.12)) for _ in range(2)]
for i, g in enumerate(scis): box((.045, .02, .36), chrome, g, (0, .01*i, -.2), bev=.008); lathe([(.05+.018*math.cos(t*pi/4), .018*sin(t*pi/4)) for t in range(9)], mat((206, 28, 34), .4), g, (0, .01*i, .06), (R(90), 0, 0), 20)

# ---------- escombros, humo, luz ----------
planks = [box((HO*2+.35, .3, .06), woodL, None, (CX, CY+(i-2)*.31, CEIL-.04-.012*(i % 2)), (0, 0, rnd.uniform(-.07, .07)), bev=.012, seg=2) for i in range(5)]
P0 = [(p.location.copy(), p.rotation_euler.copy()) for p in planks]
deb = [(box((rnd.uniform(.08, .3), rnd.uniform(.05, .14), rnd.uniform(.03, .08)), woodL if i % 3 else cm, None, (0, 0, -9), bev=.01, seg=2),
        Vector((rnd.uniform(-.6, .6), rnd.uniform(-.6, .6), 0)), Vector((rnd.uniform(-2.4, 2.4), rnd.uniform(-3.2, 1.2), rnd.uniform(-1.5, 4.))), [rnd.uniform(-14, 14) for _ in range(3)]) for i in range(46)]
smk = soft((250, 240, 224), .34, False)
puffs = [(ball(1., smk, None, (0, 0, -9), sub=3), rnd.uniform(0, 2*pi), rnd.uniform(.7, 1.3), rnd.uniform(.8, 1.2)) for i in range(26)]
beam = lathe([(HO*.8, 0), (HO*1.5, -CEIL)], None or soft((255, 236, 190), .07, True), None, (CX, CY, CEIL), n=48); 
for o in [halo, beam]+[p[0] for p in puffs]: o.visible_shadow = False
star = ball(.5, mat((255, 255, 255), .5, emit=8), None, (0, 0, -9), sub=2)
def light(kind, e, loc, rot, size=1, c=(1, 1, 1), sy=None):
    l = bpy.data.lights.new('l', kind); l.energy = e; l.color = c
    if kind == 'AREA': l.size = size; 
    if kind == 'AREA' and sy: l.shape = 'RECTANGLE'; l.size_y = sy
    if kind == 'SUN': l.angle = R(size)
    if kind == 'POINT': l.shadow_soft_size = size
    return link(bpy.data.objects.new('l', l), None, loc, rot)
sun = light('SUN', 5.2, (0, 0, 0), (R(71), 0, R(-15)), 1.0, (1, .8, .54))
gm = mat((40, 30, 20), 1)   # celosía de ventana fuera de cámara: proyecta cuadros de sol
sd = Vector((0, 0, 1)); sd.rotate(sun.rotation_euler); gob = empty(None, Vector((0, .4, .9))+sd*9); gob.rotation_euler = sun.rotation_euler
gp = [box((.26, 9, .05), gm, gob, (x, 0, 0), bev=0) for x in (-2.7, -.9, .9, 2.7)]+[box((9, .26, .05), gm, gob, (0, y, 0), bev=0) for y in (-1.7, .1, 1.9)]
for o in gp: o.visible_camera = False; o.visible_glossy = False; o.visible_diffuse = False
light('AREA', 62, (0, -1.2, 4.1), (0, 0, 0), 3.4, (1, .86, .66), 3); light('AREA', 62, (2.8, -5, 3.2), (R(62), 0, R(30)), 2.6, (1, .9, .8)); light('AREA', 55, (-3.4, 1.8, 3.6), (R(-40), R(-35), 0), 1, (.6, .85, 1))
rl = light('POINT', 0, (0, 0, 0), (0, 0, 0), .15, (1, .06, .04)); rl.parent = seat; rl.location = (.62, .4, 2.05)
hl = light('SPOT', 0, (CX, CY, CEIL+2.5), (0, 0, 0), 1, (1, .92, .74)); hl.data.spot_size = R(50); hl.data.shadow_soft_size = .1
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (1, .82, .62, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .27
cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36; cam.data.dof.use_dof = True; cam.data.clip_end = 300
def look(p, t, fov, fs=3.2, focus=None, roll=0):
    p, t = Vector(p), Vector(t); cam.location = p; q = (t-p).to_track_quat('-Z', 'Y'); e = q.to_euler(); cam.rotation_euler = e
    if roll: e.rotate_axis('Z', R(roll)); cam.rotation_euler = e
    cam.data.angle_y = R(fov) if False else R(fov); cam.data.lens = 18/math.tan(R(fov)/2); cam.data.dof.focus_distance = (Vector(focus or t)-p).length; cam.data.dof.aperture_fstop = fs

# ---------- animación ----------
def smoke_burst(sl, org, t, up, spread, size, a0=1.):
    for o, a, r, z in puffs[sl]:
        if t < 0: o.location = (0, 0, -9); o.scale = (.01,)*3; o.color = (1, 1, 1, 0); continue
        g = out(t/.55); o.location = (org[0]+math.cos(a)*r*spread*g, org[1]+sin(a)*r*spread*g*.7, org[2]+up*z*g); o.scale = (size*z*(.35+.65*g),)*3; o.color = (1, 1, 1, a0*cl(1-t/.75)**1.3)
def seatz(t):       # t desde el disparo (s): compresión previa y resorte
    if t < 0: return -.17*ease((t+.13)/.12) if t > -.13 else 0
    return .95*(1-math.exp(-t*30))*(.45+.55*spring(t, 3.2, 3.4)) if t < .9 else .4
def alarm(on, i):   # i = fotograma absoluto, igual que los pitidos
    b = on and (i // 3) % 2 == 0; dome['r'].hide_render = not on; dome['g'].hide_render = on; halo.hide_render = not on; halo.scale = (1.15,)*3 if b else (.7,)*3; rl.data.energy = (75 if b else 28) if on else 0
def bgpose(i, t, face, dx=0., look_up=0., **k):
    d = dict(loc=(-1.5+dx, .95, 0), rot=(0, 0, 24), torso=(0, 1.5*sin(t*4), 0), head=(-look_up, 0, 8+3*sin(t*3)), arm=((58+4*sin(t*9), 6), (8, 5)), elbow=(48, 10), face=face); d.update(k); bar.pose(**d)
    s = 16+13*sin(t*22); scis[0].rotation_euler = (0, R(s), 0); scis[1].rotation_euler = (0, R(-s), 0)
def client(t, face, dz=0., **k):
    d = dict(loc=(CX, CY-.03, SEATZ+dz), sit=True, torso=(0, 0, 0), head=(0, 0, 0), arm=((38, 12), (38, 12)), elbow=(52, 52), face=face); d.update(k); return d
HIDE = dict(loc=(0, 0, -20), vis=False)
FPS = 30.
def burst(hdt):
    for n, (o, (l, r)) in enumerate(zip(planks, P0)):
        q = hdt+.02; o.location = l+Vector(((n-2)*1.5*q+(-1)**n*1.6*q, (n-2)*2.0*q, (3.4-.5*n)*q-7*q*q)); o.location.z = max(.05+.05*n, o.location.z)
        k = min(q, .75); o.rotation_euler = (r[0]+(n-1.7)*7*k, (-1)**n*6*k, r[2]+(n-2.3)*4*k)
def fly(i0, i, v=.5): n = i-i0; return max(0, n)*v
def shot(k, i):
    t = i/FPS; u = i/(SHOTS[k][1]-SHOTS[k][0]); lift = 0; al = False; kid.pose(**HIDE); cli.pose(**HIDE); bar.pose(**HIDE)
    cap.hide_render = False; cap2.location = (0, 0, -9); star.location = (0, 0, -9); beam.hide_render = True; hl.data.energy = 0; lever.rotation_euler = (0, 0, 0)
    for o, *_ in deb: o.location = (0, 0, -9)
    for p, (l, r) in zip(planks, P0): p.location = l; p.rotation_euler = r
    smoke_burst(slice(None), (0, 0, 0), -1, 0, 0, 1); hs = 0
    stripe.rotation_euler = (0, 0, (SHOTS[k][0]+i)*.16)
    if k == 0:   # plano general: el cliente presume
        f = ['talkA', 'talkB', 'grin'][(i//3) % 3] if i < 27 else 'grin'
        w = sin(t*13); cli.pose(**client(t, f, torso=(0, 2.5*sin(t*6), 0), head=(3*sin(t*7), 5*sin(t*6), 6*sin(t*3.2)), arm=((38, 12), (122+10*w, -38)), elbow=(52, 58+16*w)))
        bgpose(i, t, 'calm' if i % 60 not in (18, 19, 20) else 'shut'); e = u; look((lerp(.35, .2, e), lerp(-6.7, -5.85, e), lerp(1.7, 1.75, e)), (-.42, 1.2, 2.1), 48, 4, (0, .8, 1.6))
    if k == 1:   # la silla lo descubre: alarma
        al = i >= 9; sh = sin(i*2.6)*(.012 if al else 0); j = out((i-9)/4)
        cli.pose(**client(t, 'nervous' if al else 'grin', loc=(CX+sh, CY-.03, SEATZ+.05*spring((i-9)/30, 4, 9)*(i >= 9)), torso=(0, 0, 0), head=(-4*j, 0, -16*j+2*sin(t*5)), arm=((38, 12), (38, 12)), elbow=(52, 52)))
        look((lerp(.72, .6, u), lerp(-2.35, -1.95, u), lerp(1.75, 1.8, u)), (.12, 1., 2.07), 43, 2.4, (0, .7, 2.0))
    if k == 2:   # SALES VOLANDO
        B = 4; al = i < B+6; dt = (i-B)/FPS; lift = seatz(dt); z = fly(B, i, .46)
        if z < 7: cli.pose(**client(t, 'panic', loc=(CX+.02*z, CY-.03, SEATZ+min(lift, 0)+z), sit=False, legs=((88, 82), (88, 82)) if i < B+1 else ((30, 40+30*sin(i)), (62, 20-30*sin(i))), rot=(-4*z, 9*z, 0), sq=.9 if i < B else 1.22-.03*(i-B) if i < B+7 else 1, arm=((38, 12), (38, 12)) if i < B+1 else ((165, -24), (172, -30)), elbow=(52, 52) if i < B else (12, 18), head=(-14, 0, 0)))
        up = out((i-B-1)/5); bgpose(i, t, 'up' if 1 < i-B < 21 else 'calm', look_up=26*up*(1-ease((i-19)/5)), torso=(0, -7*up*spring(max(0, dt), 2, 5), 0), arm=((58-30*up, 6+14*up), (8, 5+20*up*spring(max(0, dt), 2, 4))))
        smoke_burst(slice(0, 15), (CX, CY-.1, .45), dt, .7, 1.25, .5)
        if i >= B+5: burst((i-B-5)/FPS); beam.hide_render = False; hl.data.energy = 1500; smoke_burst(slice(15, 26), (CX, CY, CEIL-.25), (i-B-5)/FPS, -.35, 1.0, .4, .8)
        for n, (o, p, v, w) in enumerate(deb):   # caen pedazos de techo
            q = (i-B-5)/FPS-n*.004
            if q > 0: o.location = (CX+p[0]*1.3+v[0]*.45*q, CY+p[1]+v[1]*.3*q, max(.05, 4.4-2*q-7.5*q*q)); o.rotation_euler = [a*q for a in w]
        hs = .09*math.exp(-max(0, dt)*9)*(i >= B); look((lerp(.45, .36, u)+hs*sin(i*2.3), lerp(-5.1, -4.65, u), 1.3+hs*sin(i*3.1)), (-.45, 1., 1.95+.35*out((i-B)/5)*(1-ease((i-11)/9))), 49, 4, (0, .8, 1.5))
    if k == 3:   # el protagonista, confiado
        seq = [(0, 'smug'), (2, 'proudB'), (6, 'smug'), (8, 'proudA'), (12, 'proudB'), (16, 'proudA'), (20, 'proudB'), (24, 'proudA'), (28, 'proudB'), (32, 'proudA'), (36, 'smug'), (39, 'panic')]
        f = [n for a, n in seq if i >= a][-1]; al = i >= 38; g = ease((i-3)/7); nod = 5*spring((i-15)/30, 2.4, 3)*(i >= 15); p = out((i-38)/3)
        kid.pose(**client(t, f, torso=(0, 3*sin(t*4.5), 0), head=(-7*g+nod+6*p, 6*sin(t*4.5)+4, 10-6*g), arm=((38, 12), (lerp(38, 84, g), lerp(12, -16, g))), elbow=(52, lerp(52, 112+7*sin(t*11), g)), loc=(CX, CY-.03, SEATZ+.018*sin(t*9))))
        look((lerp(-.55, -.4, ease(u)), lerp(-2.7, -2.05, u), lerp(1.95, 1.98, u)), (.1, 1., 2.06), 43, 2.4, (0, .7, 2.1))
    if k == 4:   # despegue
        B = 3; al = i < B+4; dt = (i-B)/FPS; lift = seatz(dt); z = fly(B, i, .52); H = B+4; hdt = (i-H)/FPS; c0 = Vector((.25, -2.75, .75)); hole = Vector((CX, CY, CEIL))
        zz = SEATZ+min(lift, 0)+z; pos = Vector((CX, CY-.03, zz)); kk = 1.
        if zz > CEIL-.4:  # tras el techo sigue la línea de la cámara para verse por el hueco
            q = zz-(CEIL-.4); dr = (hole+Vector((0, 0, .0))-c0).normalized(); pos = Vector((CX, CY-.03, CEIL-.4))+dr*q*(1+q*.75)
        gone = i >= 19
        kid.pose(loc=pos, rot=(-6*z, 0, 14*max(0, i-H)), sq=.86 if i < B else max(1, 1.28-.04*(i-B)), legs=((88, 82), (88, 82)) if i < B+1 else ((25, 40+35*sin(i*1.1)), (60, 25-35*sin(i*1.1))), arm=((38, 12), (38, 12)) if i < B else ((160+14*sin(i), -28), (168-14*sin(i), -34)), elbow=(52, 52) if i < B else (15, 15), head=(-12, 0, 0), face='panic', vis=not gone)
        if gone: kid.root.location = (0, 0, -20)
        cap.hide_render = i >= H
        up = out((i-B-1)/5); bgpose(i, t, 'up' if i > B else 'calm', look_up=30*up, dx=-.1, arm=((58-30*up, 6+14*up), (8, 5+10*up)))
        smoke_burst(slice(0, 13), (CX, CY-.1, .45), dt, .7, 1.2, .48)
        if hdt >= 0:
            smoke_burst(slice(13, 26), (CX, CY, CEIL-.25), hdt, -.35, 1.05, .42, .8); beam.hide_render = False; hl.data.energy = 2600*cl(hdt/.1)
            burst(hdt)
            for n, (o, p, v, w) in enumerate(deb):
                q = hdt; o.location = (CX+p[0]+v[0]*q, CY+p[1]+v[1]*q, max(.04, CEIL-.05+v[2]*q-6.5*q*q)); o.rotation_euler = [a*q for a in w]
        if i >= H+5:     # la gorra vuelve sola
            q = (i-H-5)/FPS; cap2.location = (CX+.5+.16*sin(q*7), CY-.95+.1*sin(q*5), CEIL+.35-4.2*q-1.6*q*q); cap2.rotation_euler = (R(22*sin(q*9)), R(24*sin(q*7+1)), q*5)
        if False:  # el destello se dibuja en post.py
            q = (i-18)/7; star.location = c0+(hole+Vector((.05, .1, 0))-c0).normalized()*30; star.scale = (.55*sin(pi*q)+.01,)*3
        a = ease((i-B)/8); hs = (.10*math.exp(-max(0, dt)*8)*(i >= B)+.07*math.exp(-max(0, hdt)*9)*(i >= H)); c = c0+Vector((hs*sin(i*2.5), -.5*(1-ease(i/20)), hs*sin(i*3.4)))
        look(c, Vector((0, 1, 1.75)).lerp(Vector((0, .75, 3.35)), a), lerp(52, 47, ease(u)), 5, (0, 1, 2.5+a), roll=2.2*a)
    seat.location = (0, 0, .78+lift); post.scale = (1, 1, max(.3, .5+lift)); coil.scale = (1, 1, max(.3, .5+lift)); alarm(al, SHOTS[k][0]+i)
    lever.rotation_euler = (0, R(-26*ease((lift+.17)/.17) if lift < 0 else 0), 0)
    for c in (kid, cli, bar):
        for o in c.root.children_recursive:
            if o.type != 'EMPTY' and o not in c.faces.values() and not (c is kid and o.parent is cap): o.hide_render = not c.vis

# ---------- horneado: cada plano en su propio rango (sin desenfoque entre cortes) ----------
objs = [o for o in col.objects if o not in (sky, sun, gob)]
objs = [o for o in objs if not (o.parent is None and o.type == 'MESH' and o not in planks+[d[0] for d in deb]+[p[0] for p in puffs]+[cap2, star, beam])]
keys = {}
def snap(fr):
    for o in objs:
        v = (tuple(o.location), tuple(o.rotation_euler), tuple(o.scale), o.hide_render, tuple(o.color)); keys.setdefault(o, []).append((fr, v))
    for l in (rl, hl): keys.setdefault(l.data, []).append((fr, l.data.energy))
    keys.setdefault(cam.data, []).append((fr, (cam.data.lens, cam.data.dof.focus_distance)))
want = [int(x) for x in A.frames.split(',')] if ',' in A.frames or '-' not in A.frames else list(range(int(A.frames.split('-')[0]), int(A.frames.split('-')[1])+1))
jobs = []; 
for g in want:
    k = [n for n, (a, b) in enumerate(SHOTS) if a <= g < b][0]; i = g-SHOTS[k][0]
    fr = 10+g*4; jobs.append((g, fr)); shot(k, i); snap(fr); shot(k, i+1); snap(fr+1)
for o, ks in keys.items():
    vals = [v for _, v in ks]
    if all(v == vals[0] for v in vals) : 
        if isinstance(o, bpy.types.Object): o.location, o.rotation_euler, o.scale, o.hide_render, o.color = vals[0]
        continue
    for fr, v in ks:
        if isinstance(o, bpy.types.Object):
            o.location, o.rotation_euler, o.scale, o.hide_render, o.color = v
            for p in ('location', 'rotation_euler', 'scale', 'hide_render', 'color'): o.keyframe_insert(p, frame=fr)
        elif isinstance(o, bpy.types.Camera):
            o.lens, o.dof.focus_distance = v; o.keyframe_insert('lens', frame=fr); o.dof.keyframe_insert('focus_distance', frame=fr) if False else o.keyframe_insert('dof.focus_distance', frame=fr)
        else: o.energy = v; o.keyframe_insert('energy', frame=fr)
for a in bpy.data.actions:
    for lay in a.layers:
        for s_ in lay.strips:
            for bag in s_.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = A.scale
c = sc.cycles; c.samples = A.spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_prefilter = 'FAST'; c.denoising_quality = 'BALANCED'
c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 3; c.caustics_reflective = c.caustics_refractive = False
r.use_motion_blur = True; r.motion_blur_shutter = .45; r.motion_blur_position = 'START'; r.use_persistent_data = True
if A.threads: r.threads_mode = 'FIXED'; r.threads = A.threads
r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'ZIP'
for g, fr in jobs:
    p = f'{A.out}/{g:04d}.exr'
    t0 = time.time(); sc.frame_set(fr); c.seed = g; r.filepath = p; bpy.ops.render.render(write_still=True); print('FRAME', g, round(time.time()-t0, 1), flush=True)
