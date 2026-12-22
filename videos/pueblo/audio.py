"""Voz + efectos sincronizados + música original para una historia. uso: python3 audio.py TL.json OUT.wav"""
import numpy as np, sys, json
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; tl = json.load(open(sys.argv[1])); OUT = sys.argv[2]; N = int(tl['frames']/30*SR); rg = np.random.default_rng(7)
buses = {k: np.zeros((N+SR*4, 2)) for k in ('vo', 'fx', 'mu')}; PI2 = 2*np.pi
def tt(d): return np.arange(int(d*SR))/SR
def nz(d): return rg.standard_normal(int(d*SR))
def env(n, a, d): t = np.arange(n)/SR; return np.minimum(1, t/max(a, 1e-4))*np.exp(-np.maximum(0, t-a)/d)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, 23000)], 'band', fs=SR, output='sos'), x)
def lp(x, f): return sosfilt(butter(2, f, fs=SR, output='sos'), x)
def osc(f): return PI2*np.cumsum(f)/SR
def sweep(f0, f1, d, k=1.): t = tt(d); return np.sin(osc(f0*(f1/f0)**((t/d)**k)))
def fade(x, a=.004, b=.03): n = len(x); i = np.arange(n)/SR; return x*np.minimum(1, i/a)*np.minimum(1, (n/SR-i)/b)
def seq(d, *ev):
    x = np.zeros(int(d*SR))
    for t, s, g in ev: i = int(t*SR); s = s[:max(0, len(x)-i)]; x[i:i+len(s)] += s*g
    return x
def put(x, t, g=1., pan=0., bus='fx'):
    i = int(t*SR); x = np.asarray(x)*g
    if i < 0: x = x[-i:]; i = 0
    b = buses[bus]; x = x[:max(0, len(b)-i)]; b[i:i+len(x), 0] += x*np.cos((pan+1)*np.pi/4)*1.2; b[i:i+len(x), 1] += x*np.sin((pan+1)*np.pi/4)*1.2
note = lambda m: 440*2**((m-69)/12)
# ---------------- efectos ----------------
def whoosh(d=.26, lo=350, hi=3800, peak=.6):
    n = int(d*SR); u = np.linspace(0, 1, n); x = nz(d); y = np.zeros(n)
    for k in range(8): c = (k+.5)/8; f = lo*(hi/lo)**c; y += bp(x, f*.75, f*1.35)*np.exp(-((u-peak*(.4+.6*c))/.2)**2)
    return y*np.sin(np.pi*u)**.7*.9
def boom(d=.6): t = tt(d); return np.tanh(2.2*np.sin(osc(48+130*np.exp(-t*26)))*np.exp(-t*7))*.8+.5*lp(nz(d), 900)*np.exp(-t*18)
def boing(): t = tt(.75); p = osc(190+90*np.exp(-t*3)*np.sin(PI2*13*t)+150*np.exp(-t*9)); return (np.sin(p)+.5*np.sin(2*p)+.25*np.sin(3.01*p))*np.exp(-t*5.2)*.6
def crujido():
    x = np.zeros(int(.7*SR))
    for k in range(26):
        s = int(abs(rg.normal(0, .07))*SR) if k else 0; f = rg.uniform(300, 2400); n = int(.09*SR); s = min(s, len(x)-n)
        x[s:s+n] += (bp(rg.standard_normal(n), f*.7, f*1.6)*1.6+.35*np.sin(PI2*f*.5*np.arange(n)/SR))*env(n, .0006, rg.uniform(.008, .03))*rg.uniform(.3, 1)
    return x*.8+.5*lp(nz(.7), 1400)*np.exp(-tt(.7)*12)
def golpe_m(f=420): n = int(.12*SR); return (np.sin(PI2*f*tt(.12))+.5*np.sin(PI2*f*2.3*tt(.12)))*env(n, .0008, .02)+.3*bp(nz(.12), 800, 5000)*env(n, .0005, .006)
def beep(f, d=.09): t = tt(d); return fade(np.tanh(2.2*np.sin(PI2*f*t)), .004, .012)*.5
def ding(f=2093, d=1.): t = tt(d); return sum(a*np.sin(PI2*f*m*t)*np.exp(-t*k) for m, a, k in ((1, 1, 4.5), (2.0, .4, 7), (3.01, .25, 11), (5.4, .12, 18)))*np.minimum(1, t/.002)*.5
def pop(f=500): return sweep(f, f*2.1, .07)*env(int(.07*SR), .002, .02)
def clic(): n = 2880; return bp(nz(.06), 1200, 7000)*env(n, .0004, .005)+.8*np.sin(PI2*240*tt(.06))*env(n, .0004, .012)
def snip(): n = 2400; return bp(nz(.05), 3500, 11000)*env(n, .001, .010)+.35*np.sin(PI2*5200*tt(.05))*env(n, .001, .012)
def formante(src, F, t):                         # fuente glotal + resonancias
    return sum(bp(src, f/1.13, f*1.13, 1)*g for f, g in F)
def cuac(p=1.):
    d = .24; t = tt(d); f = p*(330+150*np.sin(np.pi*np.minimum(1, t/.17)))*(1+.02*np.sin(PI2*38*t)); s = 2*((np.cumsum(f)/SR) % 1)-1; s = np.tanh(3*s*(1+.5*np.sin(PI2*70*t)))
    return fade(formante(s, ((1050*p, 1.2), (2100*p, 1.), (3300*p, .5)), t)*np.sin(np.pi*np.minimum(1, t/d))**.6, .008, .05)*1.3
def estornudo():
    a = tt(.4); inh = bp(nz(.4), 900, 3500)*(a/.4)**1.5*.22; d = .5; t = tt(d); f = 330*np.exp(-t*1.2)+60; s = 2*((np.cumsum(f)/SR) % 1)-1
    v = formante(np.tanh(2*s), ((750, 1), (1700, .7), (2700, .5)), t)*env(len(t), .01, .12); sh = bp(nz(d), 2200, 9000)*env(len(t), .004, .09)*1.1; return v+sh
def ronquido():
    d = 1.5; t = tt(d); f = 52+14*np.sin(np.pi*t/d); s = 2*((np.cumsum(f)/SR) % 1)-1; e = np.where(t < .85, np.sin(np.pi*np.minimum(1, t/.85))**1.2, 0)
    y = (formante(s, ((210, 1.4), (520, .8), (1250, .35)), t)+.35*bp(nz(d), 250, 1200))*e*(1+.5*np.sin(PI2*24*t)); w = np.where(t > .9, np.sin(np.pi*np.clip((t-.9)/.6, 0, 1)), 0); return y+.12*bp(nz(d), 700, 1500)*w
def ladrido():
    def g(): t = tt(.17); f = 520*np.exp(-t*4); s = 2*((np.cumsum(f)/SR) % 1)-1; return (formante(np.tanh(3*s), ((800, 1), (1500, .8), (2600, .4)), t)+.25*bp(nz(.17), 500, 3000))*env(len(t), .008, .05)
    return seq(.7, (0, g(), 1), (.27, g(), .9))*1.2
def miau(): t = tt(.6); f = 520+280*np.sin(np.pi*(t/.6)**.7); s = 2*((np.cumsum(f)/SR) % 1)-1; k = t/.6; return fade((formante(s, ((900, 1), (2300, .5)), t)*(1-k)+formante(s, ((600, 1), (1300, .6)), t)*k)*np.sin(np.pi*k)**.5, .03, .1)
def gallo():
    parts = [(0, 560, 620, .16), (.2, 640, 700, .14), (.38, 860, 760, .3), (.7, 720, 300, .75)]; x = np.zeros(int(1.6*SR))
    for a, f0, f1, d in parts: t = tt(d); f = f0*(f1/f0)**(t/d)*(1+.025*np.sin(PI2*8*t)); s = np.tanh(2.5*np.sin(osc(f))); y = fade(formante(s, ((1100, 1), (2300, .7), (3200, .3)), t), .02, .08); i = int(a*SR); x[i:i+len(y)] += y
    return x*1.2
def telefono(): t = tt(.75); return fade((np.sin(PI2*1320*t)+np.sin(PI2*1660*t))*(np.sin(PI2*22*t) > 0)*.35, .003, .05)
def chirrido(): t = tt(.2); return fade(np.sin(osc(1500+1300*np.sin(np.pi*t/.2)))+.4*np.sin(2*osc(1500+1300*np.sin(np.pi*t/.2))), .01, .04)*.45
def retumbo(d=1.8): t = tt(d); return np.tanh(3*lp(nz(d), 90)*np.sin(np.pi*np.minimum(1, t/d))**.6*2.2)*.9+.6*np.sin(osc(38+8*np.sin(PI2*3*t)))*np.exp(-t*1.4)
def trueno():
    d = 1.8; t = tt(d); return np.tanh(1.8*(np.sin(osc(44+50*np.exp(-t*12)))*np.exp(-t*2.4)))*.9+lp(nz(d), 260)*np.exp(-t*2.2)*1.2
def susto():
    d = 1.3; t = tt(d); y = sum(np.sin(PI2*note(m)*t+rg.uniform(0, 6))+.4*np.sin(PI2*2*note(m)*t) for m in (57, 58, 63, 64, 70))*np.exp(-t*2.8)*np.minimum(1, t/.004)*.16; return y+.8*np.pad(boom(), (0, len(t)-int(.6*SR)))
def latido(): return seq(.5, (0, sweep(75, 42, .16)*env(int(.16*SR), .008, .05), 1), (.2, sweep(65, 40, .16)*env(int(.16*SR), .008, .05), .75))*1.3
def coro():
    d = 1.6; t = tt(d); y = np.zeros(len(t))
    for m in (62, 66, 69, 74, 78):
        for det in (-.08, .07): s = 2*((note(m+det)*(1+.004*np.sin(PI2*5.3*t+m))*t) % 1)-1; y += s
    return fade(formante(y, ((800, 1), (1150, .8), (2900, .25)), t), .12, .7)*.22
def fiesta():
    d = 1.4; t = tt(d); y = np.zeros(len(t))
    for k in range(14): f = rg.uniform(260, 620)*(1+.12*np.sin(np.pi*t/d))*(1+.02*np.sin(PI2*rg.uniform(4, 7)*t)); y += (2*((np.cumsum(f)/SR+rg.uniform()) % 1)-1)
    return fade(formante(y, ((900, 1), (1700, .6), (2800, .4)), t)+1.2*bp(nz(d), 700, 5000), .07, .7)*.16
def publico(): d = 2.4; t = tt(d); return fade(bp(nz(d), 350, 2400)*(.7+.3*np.sin(PI2*.9*t))*.5, .3, 1.)
def disco():                                    # raspón de vinilo
    t = tt(.5); f = 1100*np.exp(-t*5)*(1+.5*np.sin(PI2*9*t)); return fade(np.tanh(2*np.sin(osc(f)))*.35+bp(nz(.5), 600, 4000)*.4*np.exp(-t*5), .004, .1)
def silbido(): d = .75; t = tt(d); return (sweep(760, 1900, d, .7)+.3*sweep(1520, 3800, d, .7))*(1+.25*np.sin(PI2*17*t))*np.minimum(1, t/.03)*(1-t/d)**1.6*.5
def lanza(): return seq(1.4, (0, boom(), .85), (.01, boing(), .4), (0, whoosh(.5, 250, 5200, .35), .6), (.1, crujido(), .75), (.05, silbido(), .28), (.45, golpe_m(500), .25), (.55, golpe_m(380), .3), (.68, golpe_m(560), .2))
def ritmo():                                    # compás disco de 4 tiempos a 93 bpm
    b = 60/93; x = np.zeros(int(4*b*SR)); K = sweep(130, 45, .25)*env(12000, .002, .08); H = bp(nz(.06), 7000, 15000)*env(2880, .001, .018); C = bp(nz(.16), 1100, 6000)*env(7680, .001, .04)
    bs = [38, 50, 41, 53, 43, 55, 45, 57]
    for k in range(4): x[int(k*b*SR):][:len(K)] += K[:len(x)-int(k*b*SR)]
    for k in range(8):
        i = int(k*b/2*SR); h = H*(.8 if k % 2 else .3); x[i:i+len(h)] += h; t = tt(b/2*.9); s = fade(lp(2*((note(bs[k])*t) % 1)-1, 700), .004, .04)*.5; x[i:i+len(s)] += s
        if k in (2, 6): x[i:i+len(C)] += C
    for k, m in ((1, 0), (3, 0), (5, 1), (7, 1)):
        i = int(k*b/2*SR); t = tt(.16); s = sum(2*((note(q)*t) % 1)-1 for q in ((62, 65, 69) if m == 0 else (60, 64, 67)))*np.exp(-t*18)*.14; x[i:i+len(s)] += bp(s, 400, 5000)
    return x*.8
arp = lambda ms, g=.09, f=ding: seq(1.3, *[(k*g, f(note(m), .9), .8) for k, m in enumerate(ms)])
def trompa(m, d): t = tt(d); return fade(lp(np.tanh(1.5*sum(2*((note(m+q)*t) % 1)-1 for q in (-.05, .05))), 2600), .02, .07)*.35
def campana():
    d = 2.6; t = tt(d); return fade(sum(a*np.sin(PI2*f*t+k)*np.exp(-t*q) for k, (f, a, q) in enumerate(((146.8, .7, 1.1), (293.7, 1, 1.4), (349, .5, 1.9), (440, .45, 2.2), (587, .5, 2.8), (881, .25, 4), (1320, .15, 6)))), .002, .5)*.4+seq(d, (0, golpe_m(900), .4))
def mosca(): t = tt(1.5); f = 210+30*np.sin(PI2*2.3*t)+12*np.sin(PI2*7*t); s = 2*((np.cumsum(f)/SR) % 1)-1; return fade(bp(np.tanh(2*s), 250, 2600)*(.55+.45*np.sin(PI2*1.3*t+1)), .08, .2)*.5
S = dict(campana=campana, mosca=mosca, lanza=lanza, silbido=silbido, golpe=lambda: seq(.9, (0, boom(), 1), (.02, crujido(), .35)), crujido=crujido, tijera=lambda: seq(.2, (0, snip(), 1), (.07, snip(), .7)), pop=pop, viento=lambda: fade(bp(nz(1.1), 300, 1400)*.45, .3, .5),
 alarma=lambda: seq(.6, *[(k*.1, beep(988 if k % 2 else 784), 1) for k in range(6)]), trueno=trueno, susto=susto, miau=miau, grillo=lambda: seq(.9, *[(a+k*.045, fade(np.sin(PI2*4300*tt(.03)), .004, .01), .35) for a in (0, .4) for k in range(4)]),
 ding=ding, fiesta=fiesta, ronquido=ronquido, paso=lambda: seq(.9, (0, boom(), 1.1), (0, retumbo(.8), .4)), ladrido=ladrido, chirrido=lambda: seq(.45, (0, chirrido(), 1), (.2, chirrido()[::-1], .7)), tecla=lambda: seq(.4, *[(k*.09, clic(), rg.uniform(.4, .8)) for k in range(4)]),
 pasitos=lambda: seq(1.1, *[(k*.13, golpe_m(170+rg.uniform(-20, 30)), .7) for k in range(8)]), tictac=lambda: seq(1.6, *[(k*.4, golpe_m(1500 if k % 2 else 1900), .5) for k in range(4)]), telefono=telefono, latido=latido, estornudo=estornudo, retumbo=retumbo,
 cuac=lambda: cuac(rg.uniform(.9, 1.15)), cuacs=lambda: seq(1.9, *[(rg.uniform(0, 1.6), cuac(rg.uniform(.7, 1.45)), rg.uniform(.15, .5)) for _ in range(38)]), brillo=lambda: arp((86, 90, 93, 98), .06), silbato=lambda: fade(np.sin(osc(2750+130*np.sign(np.sin(PI2*32*tt(.6))))), .01, .06)*.4, publico=publico, disco=disco,
 fanfarria=lambda: seq(1.5, (0, trompa(62, .13), 1), (.15, trompa(62, .13), 1), (.3, trompa(66, .13), 1), (.45, trompa(69, .8), 1), (.45, trompa(62, .8), .7), (.45, trompa(66, .8), .7)), clic=clic, fush=lambda: seq(1., (0, whoosh(.9, 180, 6500, .3), 1.1), (.04, boom(), .4)), splash=lambda: fade(bp(nz(.35), 500, 3000)*np.exp(-tt(.35)*11), .004, .05)*.8,
 gallotriste=gallo, zumbido=lambda: fade(np.tanh(3*np.sin(PI2*100*tt(.7)))*(rg.random(33601)[(tt(.7)*24).astype(int)] > .4)*.25, .004, .05), coro=coro, ritmo=ritmo, toc=lambda: seq(.4, (0, golpe_m(150), 1.3), (0, boom(), .5)))
RMS = dict(mosca=.08, alarma=.10, silbato=.08, telefono=.10, chirrido=.09, ritmo=.13, cuac=.15, cuacs=.13, fiesta=.10, publico=.08, coro=.09, viento=.05, zumbido=.07)
def fx(n, t, g):
    x = S[n](); a = np.sqrt(np.mean(np.sort(np.abs(x))[-int(.2*SR):]**2)); put(x/max(a, 1e-6)*RMS.get(n, .17)*1.5, t, g*.62, rg.uniform(-.22, .22))
for i, l in enumerate(tl['lines']):
    for k, c in enumerate(l['cuts']):
        if i or k: put(whoosh(), c/30-.14, .20, rg.uniform(-.35, .35))
    for n, t, g in l['sfx']: fx(n, t, g)
    for w, t, key in l['words']:
        if key and w.strip(): put(pop(rg.uniform(420, 560)), t, .055)
    x = wavfile.read(l['vo'][0])[1]/32768.; v = np.abs(x) > .02; put(x/np.sqrt(np.mean(x[v]**2))*.16, l['vo'][1], .84, 0, 'vo')
# ---------------- música original: armonía y patrón propios de cada historia ----------------
def pizz(m, d=.45): f = note(m); t = tt(d); return sum(np.sin(PI2*f*h*t)/h**1.4*np.exp(-t*(7+3.2*h)) for h in range(1, 7))*np.minimum(1, t/.003)
def marim(m, d=.5): f = note(m); t = tt(d); return (np.sin(PI2*f*t)*np.exp(-t*8)+.35*np.sin(PI2*f*3.93*t)*np.exp(-t*22))*np.minimum(1, t/.002)
def epiano(m, d=1.4): f = note(m); t = tt(d); return fade(np.sin(PI2*f*t+.9*np.exp(-t*3)*np.sin(PI2*f*t))*np.exp(-t*2.1), .004, .15)
def cajam(m, d=2.2): f = note(m); t = tt(d); return (np.sin(PI2*f*t)*np.exp(-t*2.4)+.3*np.sin(PI2*f*2.76*t)*np.exp(-t*6))*np.minimum(1, t/.002)
def colchon(ms, d, g=.05):
    t = tt(d); y = np.zeros(len(t))
    for m in ms:
        for det in (-.07, .06): p = PI2*note(m+det)*t+rg.uniform(0, 6); y += np.sin(p)+.3*np.sin(2*p)+.12*np.sin(3*p)
    return fade(y, d*.18, d*.22)*g
def hat(g=1): return bp(nz(.04), 6500, 14000)*env(1920, .0005, .009)*g
def palma(): return bp(nz(.12), 900, 5000)*env(5760, .001, .03)
def bombo(): return sweep(110, 45, .2)*env(9600, .002, .06)
m = tl['music']; sty = m['style']; b = 60/m['bpm']; T = tl['frames']/30; mu = lambda x, t, g, p=0: put(x, t, g, p, 'mu')
P = {'travieso': [(50, 'm'), (50, 'm'), (55, 'm'), (57, 'M')], 'juguete': [(50, 'M'), (55, 'M'), (52, 'm'), (57, 'M')], 'calido': [(50, 'M'), (57, 'M'), (59, 'm'), (55, 'M')], 'misterio': [(45, 'm'), (41, 'M'), (50, 'm'), (52, 'M')]}[sty]
if m.get('prog'): P = [tuple(x) for x in m['prog']]
bar = 0; t = 0.
while t < T+.1:
    r, q = P[bar % 4]; ch = [r, r+(4 if q == 'M' else 3), r+7]; hi = [c+12 for c in ch]; e = b/2; v = bar % 8 >= 4
    if sty == 'travieso':
        for k, n in enumerate((r-12, None, r-5, None, r-12, None, r-5, r-6)): n and mu(pizz(n, .5), t+k*e, .5, -.15)
        for k, n in enumerate((None, hi[0], hi[1], None, hi[2], None, hi[2]-1, hi[1]) if not v else (None, hi[2], None, hi[1], hi[0], hi[1], None, hi[2])): n and (mu(pizz(n, .4), t+k*e, .32, .3), mu(marim(n+12, .3), t+k*e, .10, -.35))
        for k in range(8): mu(hat(), t+k*e, .10 if k % 2 else .05, .4)
        mu(colchon(hi, 4*b, .018), t, 1)
    elif sty == 'juguete':
        for k, n in enumerate((r-12, r-5, r-12, r-5)): mu(pizz(n, .4), t+k*b, .5, -.1); mu(sum(pizz(c, .22) for c in hi), t+k*b+e, .14, .25)
        mel = (hi[2], None, hi[1], hi[2], hi[0]+12, None, hi[2], hi[1]) if not v else (hi[1], hi[2], hi[0]+12, None, hi[2], None, hi[1], hi[0])
        for k, n in enumerate(mel): n and (mu(marim(n, .5), t+k*e, .34, .25), mu(marim(n+12, .3), t+k*e, .10, -.3))
        for k in (1, 3): mu(palma(), t+k*b, .10, .1)
        for k in range(8): mu(hat(), t+k*e, .07, -.4)
    elif sty == 'calido':
        for k in (0, 1.5, 2.5): [mu(epiano(c, 1.5), t+k*b+j*.012, .17, (-.4, 0, .4)[j]) for j, c in enumerate(hi)]
        for k, n in ((0, r-12), (1.5, r-12), (2, r-5), (3.5, r-12)): mu(pizz(n, .6), t+k*b, .5)
        for k, n in (((.5, hi[2]+12), (1, hi[1]+12), (2.5, hi[0]+12), (3, hi[2])) if not v else ((0, hi[0]+12), (1.5, hi[1]+12), (3, hi[2]+12))): mu(cajam(n, 1.2), t+k*b, .10, .35)
        for k in (0, 2): mu(bombo(), t+k*b, .35)
        for k in (1, 3): mu(palma(), t+k*b, .10)
        for k in range(8): mu(hat(), t+(k+(.12 if k % 2 else 0))*e, .06, .3)
    else:
        mu(colchon([r-12, r, *ch[1:]], 4*b+.4, .05), t, 1); mu(colchon([r-12], 4*b, .09), t, 1)
        for k, n in enumerate((hi[0]+12, hi[2]+12, hi[1]+12, hi[2]+12) if not v else (hi[2]+12, hi[1]+12, hi[0]+12, hi[2]+11)): mu(cajam(n), t+k*b, .20, (-.4, .4)[k % 2]); mu(cajam(n), t+k*b+b*.75, .06, (.5, -.5)[k % 2])
        for k in (0, 2): mu(latido(), t+k*b, .16)
        for k in range(4): mu(golpe_m(2100 if k % 2 else 1700), t+k*b, .025, .5)
    t += 4*b; bar += 1
g = np.ones(N+SR*4)                                 # tramos 'quiet': la música se retira
for l in tl['lines']:
    if l['quiet']: g[int(l['f0']/30*SR):int(l['f1']/30*SR)] = .62 if sty == 'misterio' else .33
for l in tl['lines']:
    for n, t0, _ in l['sfx']:
        if n in ('disco',): g[int(t0*SR):int(l['f1']/30*SR)] = .04
        if n == 'ritmo': g[int(t0*SR):int((t0+2.6)*SR)] = .12
g = np.convolve(g, np.ones(7200)/7200, 'same')[:, None]
ir = np.stack([nz(.4), nz(.4)], 1)*np.exp(-tt(.4)*15)[:, None]; ir = np.stack([bp(ir[:, c], 250, 6000) for c in (0, 1)], 1); ir /= np.sqrt((ir**2).sum(0))
rev = lambda x, w: x+w*np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)
fxb = rev(buses['fx'], .14); vo = rev(buses['vo'], .035); M = rev(buses['mu'], .2)*g; act = np.abs(M).max(1) > 1e-3
M *= {'misterio': .072}.get(sty, .068)/np.sqrt((M[act]**2).mean())
box = lambda x, n: np.convolve(x, np.ones(n)/n, 'same')
ev = np.sqrt(np.maximum(0, box((vo**2).mean(1), 2400))); duck = box(1-.42*np.clip(ev/.08, 0, 1), 4800)[:, None]; fe = np.sqrt(np.maximum(0, box((fxb**2).mean(1), 1200)))[:, None]
f_, m_ = fxb*(1-.38*np.clip(ev/.08, 0, 1))[:, None], M*duck*(1-.35*np.clip(fe/.2, 0, 1)); mix = (vo+f_+m_)[:N]
n = int(.25*SR); mix[-n:] *= np.linspace(1, 0, n)[:, None]; mix = np.tanh(mix*1.85)/1.05*.88
wavfile.write(OUT, SR, (np.clip(mix, -.84, .84)*32000).astype('int16'))
r = lambda x, a: 20*np.log10(np.sqrt((x[a]**2).mean())+1e-9); s = (ev > .03)[:N]
print(tl['id'], 'voz %.1f  fx(con voz) %.1f  música(con voz) %.1f  música(huecos) %.1f' % (r(vo[:N], s), r(f_[:N], s), r(m_[:N], s), r(m_[:N], ~s)))
for k, x in (('vo', vo), ('fx', f_), ('mu', m_)): wavfile.write(OUT.replace('.wav', f'_{k}.wav'), SR, (np.clip(x[:N], -1, 1)*32000).astype('int16'))
