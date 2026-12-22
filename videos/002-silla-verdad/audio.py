"""Música ambiente + efectos sintetizados y sincronizados por fotograma. uso: python3 audio.py DIR_VOZ OUT.wav"""
import numpy as np, sys, subprocess
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; N = SR*5; rg = np.random.default_rng(3); V, OUT = sys.argv[1:3]
buses = {k: np.zeros((N+SR*2, 2)) for k in ('vo', 'fx', 'mu')}
def env(n, a, d): t = np.arange(n)/SR; return np.minimum(1, t/max(a, 1e-4))*np.exp(-np.maximum(0, t-a)/d)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, 23000)], 'band', fs=SR, output='sos'), x)
def lp(x, f): return sosfilt(butter(2, f, fs=SR, output='sos'), x)
def nz(d): return rg.standard_normal(int(d*SR))
def tt(d): return np.arange(int(d*SR))/SR
def sweep(f0, f1, d, k=1.): t = tt(d); return np.sin(2*np.pi*np.cumsum(f0*(f1/f0)**((t/d)**k))/SR)
def put(x, t, g=1., pan=0., bus='fx'):
    i = int(t*SR); x = np.asarray(x)*g
    if i < 0: x = x[-i:]; i = 0
    b = buses[bus]; x = x[:len(b)-i]; b[i:i+len(x), 0] += x*np.cos((pan+1)*np.pi/4)*1.2; b[i:i+len(x), 1] += x*np.sin((pan+1)*np.pi/4)*1.2
fr = lambda f: f/30
# --- efectos ---
def whoosh(d, lo=300, hi=3500, peak=.6):
    n = int(d*SR); u = np.linspace(0, 1, n); x = nz(d); y = np.zeros(n); K = 8
    for k in range(K):
        c = (k+.5)/K; f = lo*(hi/lo)**c; y += bp(x, f*.75, f*1.35)*np.exp(-((u-peak*(.4+.6*c))/.2)**2)
    return y*np.sin(np.pi*u)**.7*.9
def snip(): return bp(nz(.05), 3500, 11000)*env(2400, .001, .010)+.35*np.sin(2*np.pi*5200*tt(.05))*env(2400, .001, .012)
def boom():
    t = tt(.55); return np.tanh(2.2*np.sin(2*np.pi*np.cumsum(48+130*np.exp(-t*26))/SR)*np.exp(-t*7))*.8+.5*lp(nz(.55), 900)*np.exp(-t*18)
def boing():
    t = tt(.75); f = 190+90*np.exp(-t*3)*np.sin(2*np.pi*13*t)+150*np.exp(-t*9); p = 2*np.pi*np.cumsum(f)/SR; return (np.sin(p)+.5*np.sin(2*p)+.25*np.sin(3.01*p))*np.exp(-t*5.2)*.6
def crack():
    x = np.zeros(int(.7*SR))
    for k in range(26):
        s = int(abs(rg.normal(0, .07))*SR) if k else 0; f = rg.uniform(300, 2400); n = int(.09*SR); s = min(s, len(x)-n)
        x[s:s+n] += (bp(rg.standard_normal(n), f*.7, f*1.6)*1.6+.35*np.sin(2*np.pi*f*.5*np.arange(n)/SR))*env(n, .0006, rg.uniform(.008, .03))*rg.uniform(.3, 1)
    return x*.8+.5*lp(nz(.7), 1400)*np.exp(-tt(.7)*12)
def knock(f=420): return (np.sin(2*np.pi*f*tt(.09))+.5*np.sin(2*np.pi*f*2.3*tt(.09)))*env(int(.09*SR), .0008, .016)+.3*bp(nz(.09), 800, 5000)*env(int(.09*SR), .0005, .006)
def beep(f, d=.085): t = tt(d); return np.tanh(2.2*np.sin(2*np.pi*f*t))*np.minimum(1, np.minimum(t/.004, (d-t)/.012))*.5
def ding(f=2093, d=1.): t = tt(d); return sum(a*np.sin(2*np.pi*f*m*t)*np.exp(-t*k) for m, a, k in ((1, 1, 4.5), (2.0, .4, 7), (3.01, .25, 11), (5.4, .12, 18)))*np.minimum(1, t/.002)*.5
def pop(f=500): return sweep(f, f*2.1, .06)*env(int(.06*SR), .002, .018)
def click(): return bp(nz(.03), 1200, 7000)*env(1440, .0004, .005)+.5*np.sin(2*np.pi*240*tt(.03))*env(1440, .0004, .008)
def scream(d=.7):   # silbido cómico que se aleja
    t = tt(d); return (sweep(760, 1900, d, .7)+.3*sweep(1520, 3800, d, .7))*(1+.25*np.sin(2*np.pi*17*t))*np.minimum(1, t/.03)*(1-t/d)**1.6*.4
CUT = [34, 57, 82, 124]
put(whoosh(.35, 200, 2000, .5), -.08, .22)
for f in (4, 10, 16, 25): put(snip(), fr(f), .16, -.45); put(snip(), fr(f)+.055, .11, -.45)
for c in CUT: put(whoosh(.24, 350, 3800), fr(c)-.14, .30, rg.uniform(-.3, .3))
put(click(), fr(35), .3)
for f in range(43, 67, 6): put(beep(988 if (f//6) % 2 else 784), fr(f), .20, .35)          # alarma (parpadeo cada 6 f)
def launch(f):
    put(sweep(150, 90, .12)*env(int(.12*SR), .02, .08), fr(f-3), .30); put(boom(), fr(f), .72); put(boing(), fr(f)+.01, .32); put(whoosh(.45, 250, 5200, .35), fr(f)-.03, .55)
launch(61); put(crack(), fr(64), .62); put(boom(), fr(64), .25); put(scream(.6), fr(62), .17, .15)
for f, g in ((72, .3), (74, .4), (77, .25), (79, .32), (81, .2)): put(knock(rg.uniform(300, 620)), fr(f), g*.8, rg.uniform(-.7, .7))
put(pop(420), fr(84), .16)                                                                # gesto de la mano
for f in (90, 95, 99): put(pop(620), fr(f), .0)
for f in (120, 126): put(beep(1175, .07), fr(f), .26, .35)                                  # alarma del protagonista
launch(127); put(crack(), fr(130), .85); put(boom(), fr(130), .4); put(scream(.62), fr(128), .26)
for f, g in ((138, .3), (140, .42), (142, .28), (144, .34), (146, .2)): put(knock(rg.uniform(280, 600)), fr(f), g*.8, rg.uniform(-.7, .7))
put(ding(2349, .8), fr(144), .36, .1); put(ding(3520, .6), fr(145), .16, .1); put(whoosh(.3, 500, 1800, .5), fr(140), .12)
# --- música ambiente: cama cálida + pizzicato travieso, 120 bpm, Re menor ---
def note(m): return 440*2**((m-69)/12)
def pizz(f, d=.4): t = tt(d); return sum(np.sin(2*np.pi*f*h*t)/h**1.4*np.exp(-t*(7+3.2*h)) for h in range(1, 8))*np.minimum(1, t/.003)
b = .25; bass = [38, None, 45, None, 38, None, 44, None, 43, None, 38, None, 45, 44, 43, 41]; mel = [None, 62, 65, None, 69, None, 68, 65, None, 62, 67, None, 65, None, 64, None]
for k in range(20):
    t = k*b
    if t >= 4.2: break   # la música se corta con el despegue
    if bass[k % 16]: put(pizz(note(bass[k % 16]), .5), t, .5, -.1, 'mu')
    if mel[k % 16]: put(pizz(note(mel[k % 16]), .4), t, .30, .3, 'mu'); put(pizz(note(mel[k % 16]+12), .3), t+.004, .08, -.3, 'mu')
    put(bp(nz(.03), 6000, 14000)*env(1440, .0005, .007), t, .07 if k % 2 else .035, .4, 'mu')
t = tt(5.); pad = np.zeros((N, 2))
for m, p in ((50, -.5), (57, .5), (62, -.2), (65, .3)):
    for det in (-.12, .1): x = np.sin(2*np.pi*note(m+det)*t+rg.uniform(0, 6))+.3*np.sin(4*np.pi*note(m+det)*t); pad += np.outer(x*(1+.2*np.sin(2*np.pi*.4*t+p*6)), [1-p*.5, 1+p*.5])*.05
buses['mu'][:N] += pad*np.minimum(1, t/.15)[:, None]
buses['mu'][:N] += np.stack([lp(nz(5.), 500), lp(nz(5.), 500)], 1)*.035     # tono de sala
put(pizz(note(50), .9)+pizz(note(57), .9)+pizz(note(62), .9)+pizz(note(65), .9), fr(144), .32, 0, 'mu')
# --- voz (tiempos = los de los subtítulos) ---
for k, at in enumerate((.05, 1.90, 2.76, 3.27)):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{V}/p{k}_0.8.wav', '-af', 'atempo=1.08,highpass=f=85,equalizer=f=3200:t=q:w=1:g=3.5,equalizer=f=220:t=q:w=1:g=-1.5,acompressor=threshold=-20dB:ratio=3.5:attack=4:release=70:makeup=2', '-ar', str(SR), '-ac', '1', f'{V}/q{k}.wav'], check=True)
    x = wavfile.read(f'{V}/q{k}.wav')[1]/32768.; x = x/np.sqrt(np.mean(x[np.abs(x) > .02]**2))*.16; print(k, at, round(at+len(x)/SR, 2)); put(x, at, .84, 0, 'vo')
# reverberación corta de local
ir = np.stack([nz(.35), nz(.35)], 1)*np.exp(-tt(.35)*17)[:, None]; ir = np.stack([bp(ir[:, c], 250, 6000) for c in (0, 1)], 1); ir /= np.sqrt((ir**2).sum(0))
def rev(x, w): return x+w*np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)
fx = rev(buses['fx'], .16); vo = rev(buses['vo'], .045); mu = buses['mu']*.42
e = np.sqrt(np.convolve((vo**2).mean(1), np.ones(2400)/2400, 'same')); duck = 1-.45*np.clip(e/.08, 0, 1); duck = np.convolve(duck, np.ones(2400)/2400, 'same')[:, None]
fe = np.sqrt(np.convolve((fx**2).mean(1), np.ones(1200)/1200, 'same'))[:, None]
mix = vo*1.0+fx*(.62+.38*(duck-.55)/.45)+mu*duck*(1-.4*np.clip(fe/.2, 0, 1)); mix = mix[:N]
mix[-int(.05*SR):] *= np.linspace(1, 0, int(.05*SR))[:, None]; mix = np.clip(np.tanh(mix*1.35)/1.1*.89, -.8, .8)
wavfile.write(OUT, SR, (np.clip(mix, -1, 1)*32000).astype('int16'))
for n, x in (('vo', vo), ('fx', fx), ('mu', mu*duck)): wavfile.write(OUT.replace('.wav', f'_{n}.wav'), SR, (np.clip(x[:N], -1, 1)*32000).astype('int16'))
