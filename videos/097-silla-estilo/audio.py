"""Music bed + SFX synced to the frame timeline of silla.py (30 fps)."""
import numpy as np, wave
SR = 44100; DUR = 5.0; N = int(SR * DUR); rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)
def t_(d): return np.arange(int(SR * d)) / SR
def env(n, a, r):
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    e *= np.exp(-np.arange(n) / SR / r); return e
def put(sig, at, gain=1.0, pan=0.0):
    i = int(at * SR); j = min(N, i + len(sig)); s = sig[:j - i] * gain
    L[i:j] += s * (1 - max(0, pan)); R[i:j] += s * (1 + min(0, pan))
def lp(x, a):   # one-pole low-pass, a in (0,1)
    y = np.zeros_like(x); acc = 0.0
    for k in range(len(x)): acc += a * (x[k] - acc); y[k] = acc
    return y
def bp_noise(d, f0, f1, q=1.2):
    """white noise through a sweeping RBJ band-pass biquad (2 cascaded stages) -> airy swoosh"""
    n = rng.standard_normal(int(SR * d)); f = np.geomspace(f0, f1, len(n)); y = n
    for _ in range(2):
        out = np.zeros_like(y); x1 = x2 = y1 = y2 = 0.0
        for k in range(len(y)):
            if k % 32 == 0:
                w0 = 2 * np.pi * f[k] / SR; al = np.sin(w0) / (2 * q); a0 = 1 + al
                b0, b2, a1, a2 = al / a0, -al / a0, -2 * np.cos(w0) / a0, (1 - al) / a0
            v = b0 * y[k] + b2 * x2 - a1 * y1 - a2 * y2
            x2, x1 = x1, y[k]; y2, y1 = y1, v; out[k] = v
        y = out
    return y
F = lambda fr: fr / 30.0
# ------------------------------------------------ music: lo-fi pad + pluck arpeggio + soft beat (96 bpm)
bpm = 96; beat = 60 / bpm
def note(m): return 440 * 2 ** ((m - 69) / 12)
chords = [[53, 57, 60, 64], [50, 53, 57, 60], [55, 59, 62, 65], [52, 55, 59, 62]]   # Fmaj7 Dm7 G7 Em7
mus_L = np.zeros(N); mus_R = np.zeros(N)
for ci in range(4):
    st = ci * 2 * beat; d = 2 * beat + 0.3; tt = t_(d)
    pad = sum(np.sin(2 * np.pi * note(m) * tt + np.sin(2 * np.pi * 0.3 * tt) * 0.3) * 0.5 + np.sin(2 * np.pi * note(m) * 2.003 * tt) * 0.12 for m in chords[ci])
    e = np.minimum(1, tt / 0.35) * np.minimum(1, (d - tt) / 0.3); i = int(st * SR); j = min(N, i + len(tt))
    if i < N: mus_L[i:j] += (pad * e)[:j - i] * 0.05; mus_R[i:j] += (pad * e)[:j - i] * 0.05
    bass = np.sin(2 * np.pi * note(chords[ci][0] - 12) * tt) * np.exp(-tt * 1.2) * 0.16
    if i < N: mus_L[i:j] += bass[:j - i]; mus_R[i:j] += bass[:j - i]
for k in range(int(DUR / (beat / 2)) + 1):           # eighth-note pluck arpeggio (electric-piano-ish)
    at = k * beat / 2; ci = min(3, int(at / (2 * beat))); m = chords[ci][[0, 2, 1, 3, 2, 1, 3, 2][k % 8]] + 12
    tt = t_(0.5); pl = (np.sin(2 * np.pi * note(m) * tt) + 0.3 * np.sin(2 * np.pi * note(m) * 3 * tt) * np.exp(-tt * 9)) * np.exp(-tt * 6) * 0.07
    i = int(at * SR); j = min(N, i + len(tt)); pan = 0.25 if k % 2 else -0.25
    if i < N: mus_L[i:j] += pl[:j - i] * (1 - pan); mus_R[i:j] += pl[:j - i] * (1 + pan)
for k in range(int(DUR / beat) + 1):                 # soft kick on 1&3, brush hat on off-beats
    at = k * beat; tt = t_(0.25)
    if k % 2 == 0:
        kick = np.sin(2 * np.pi * (50 + 60 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 14) * 0.18
        i = int(at * SR); j = min(N, i + len(tt)); mus_L[i:j] += kick[:j - i]; mus_R[i:j] += kick[:j - i]
    h = rng.standard_normal(int(SR * 0.06)); h = (h - lp(h, 0.5)) * np.exp(-np.arange(len(h)) / SR * 60) * 0.03
    i = int((at + beat / 2) * SR); j = min(N, i + len(h))
    if i < N: mus_L[i:j] += h[:j - i]; mus_R[i:j] += h[:j - i]
vin = rng.standard_normal(N) * 0.004; mus_L += vin; mus_R += vin   # vinyl hiss
fade = np.minimum(1, np.arange(N) / SR / 0.25) * np.minimum(1, (DUR - np.arange(N) / SR) / 0.45)
# duck the music under big hits (sidechain feel)
duck = np.ones(N)
for fr in (34, 74, 122):
    i = int(F(fr) * SR); n = int(0.35 * SR); duck[i:i + n] = np.minimum(duck[i:i + n], 1 - 0.55 * np.exp(-np.arange(min(n, N - i)) / SR / 0.12))
L += mus_L * fade * duck; R += mus_R * fade * duck
# ------------------------------------------------ SFX
def whoosh(d, f0, f1, g=0.5):
    x = bp_noise(d, f0, f1); tt = t_(d); return x / (np.abs(x).max() + 1e-9) * np.sin(np.pi * tt / d) ** 1.5 * g
def pop(f0, g=0.5, d=0.12):
    tt = t_(d); f = f0 * (1.6 - 0.6 * np.minimum(1, tt / 0.03)); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-tt * 38) * g
def thump(f0=90, g=0.9):
    tt = t_(0.35); f = f0 * np.exp(-tt * 9) + 38; ph = 2 * np.pi * np.cumsum(f) / SR
    n = rng.standard_normal(len(tt)) * np.exp(-tt * 60) * 0.25
    return (np.sin(ph) * np.exp(-tt * 10) + lp(n, 0.2)) * g
def squeak(f0, f1, d=0.22, g=0.12):
    tt = t_(d); f = np.linspace(f0, f1, len(tt)) * (1 + 0.04 * np.sin(2 * np.pi * 28 * tt)); ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)) * np.sin(np.pi * tt / d) * g
def tap(g=0.18):
    tt = t_(0.06); n = rng.standard_normal(len(tt)); return (lp(n, 0.35) * 2 + np.sin(2 * np.pi * 180 * tt)) * np.exp(-tt * 70) * g
def bell(f0, g=0.15, d=1.2):
    tt = t_(d); return sum(a * np.sin(2 * np.pi * f0 * r * tt) * np.exp(-tt * k) for a, r, k in ((1, 1, 3), (0.5, 2.76, 6), (0.25, 5.4, 9))) * np.minimum(1, tt / 0.004) * g
def click(g=0.35):
    tt = t_(0.03); return (rng.standard_normal(len(tt)) * 0.6 + np.sign(np.sin(2 * np.pi * 2200 * tt))) * np.exp(-tt * 180) * g
def rumble(d, g=0.25):
    tt = t_(d); n = lp(lp(lp(rng.standard_normal(len(tt)), 0.03), 0.04), 0.05) * 40; clicks = np.zeros(len(tt))
    for k in range(0, len(tt), int(SR * 0.055)): clicks[k:k + 200] += np.exp(-np.arange(min(200, len(tt) - k)) / 30) * 0.5
    return (n + lp(lp(clicks, 0.08), 0.08) * 3) * np.sin(np.pi * tt / d) ** 0.7 * g
def riser(d, g=0.25):
    tt = t_(d); x = bp_noise(d, 400, 5000, 2.0); x /= np.abs(x).max() + 1e-9; return x * (tt / d) ** 2 * g
def power_on(g=0.22):
    tt = t_(0.35); f = 300 + 1200 * (tt / 0.35) ** 0.6; ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * 0.7 + np.sin(2 * ph) * 0.2) * np.exp(-tt * 4) * np.minimum(1, tt / 0.01) * g
# timeline (frames -> seconds), each SFX sits on its visual frame
put(whoosh(0.32, 300, 2500, 0.35), F(7), pan=-0.5)                      # run in
for fr in (9, 11, 13, 15): put(tap(0.2), F(fr), pan=-0.4)               # footsteps
put(pop(260, 0.45, 0.16), F(16), pan=-0.3); put(squeak(500, 900, 0.12, 0.06), F(16))   # landing boing
put(whoosh(0.3, 400, 2800, 0.32), F(24))                                # jump up
put(thump(85, 1.0), F(34)); put(squeak(700, 520, 0.3, 0.12), F(35))      # land on seat + chair squeak
put(squeak(900, 1100, 0.18, 0.07), F(38))                               # swivel starts
for fr, pan in ((44, 0.6), (53, -0.6), (63, 0.5)): put(whoosh(0.28, 600, 2400, 0.3), F(fr), pan=pan)   # spin passes
put(riser(0.33, 0.25), F(63)); put(bell(523.25, 0.12, 1.5), F(74)); put(bell(784, 0.08, 1.5), F(74)); put(thump(60, 0.35), F(74))  # rays burst
for fr, f0 in ((80, 880), (88, 1046.5), (96, 1318.5)): put(pop(f0, 0.4), F(fr)); put(bell(f0, 0.05, 0.4), F(fr))   # icon pops (rising)
put(rumble(0.62, 0.06), F(104))                                          # wheels rolling
put(thump(110, 0.8), F(122)); put(bell(2093, 0.06, 0.5), F(126), pan=0.5)   # bump + mug clink
put(click(0.35), F(126), pan=0.4); put(power_on(0.2), F(126), pan=0.3)  # monitor turns on
for fr, f0, pan in ((130, 2637, -0.5), (132, 3136, 0.5), (135, 2349, -0.3), (137, 3520, 0.3)): put(bell(f0, 0.06, 0.6), F(fr), pan=pan)  # sparkles
put(bell(1568, 0.1, 1.0), F(134)); put(bell(2093, 0.08, 1.0), F(135))   # check badge ding
# ------------------------------------------------ master
mix = np.stack([L, R], 1)
mix = np.tanh(mix * 1.4) / np.tanh(1.4)
mix *= 0.89 / np.abs(mix).max()
w = wave.open("audio.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()
print("ok")
