"""Voz (piper) + tiempos por palabra (whisper) -> timeline.json y vo.wav. uso: python3 timeline.py stories.json ID OUTDIR VOZ.onnx"""
import sys, json, os, re, subprocess, hashlib, difflib, numpy as np
from scipy.io import wavfile
os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
SJ, ID, OUT, VOZ = sys.argv[1:5]; st = json.load(open(SJ))[ID]; os.makedirs(OUT+'/v', exist_ok=True); SR = 48000
norm = lambda s: re.sub(r'[^a-záéíóúüñ0-9]', '', s.lower())
W = None
def whisper(x):
    global W
    if W is None:
        from faster_whisper import WhisperModel; W = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=1)
    s, _ = W.transcribe(x, language='es', word_timestamps=True, beam_size=1); return [(norm(w.word), float(w.start), float(w.end)) for g in s for w in g.words]
f0 = 0; lines = []; track = []
for i, l in enumerate(st['lines']):
    say = re.sub(r'\*', '', l['text']); v = l.get('voice'); h = hashlib.md5((say+str(v)+'3').encode()).hexdigest()[:10]; wav = f'{OUT}/v/{h}.wav'; js = f'{OUT}/v/{h}.json'
    if not os.path.exists(js):
        subprocess.run(['piper', '-m', VOZ, '-s', '0', '--length-scale', '0.80', '--noise-scale', '0.6', '--noise-w-scale', '0.65', '--sentence-silence', '0.12', '-f', wav+'.r.wav'], input=say.encode(), check=True, capture_output=True)
        tr = 'silenceremove=start_periods=1:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_threshold=-42dB,areverse'
        fx = {'gigante': 'asetrate=22050*0.74,aresample=48000,atempo=0.838,', 'sombra': 'asetrate=22050*0.84,aresample=48000,atempo=1.12,aecho=0.8:0.5:55|110:0.28|0.16,', 'otro': 'asetrate=22050*0.88,aresample=48000,atempo=1.16,', 'nino': 'asetrate=22050*1.2,aresample=48000,atempo=0.92,', 'pato': 'asetrate=22050*1.45,aresample=48000,atempo=0.8,'}.get(v, 'atempo=1.06,')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav+'.r.wav', '-af', tr+','+fx+'highpass=f=80,equalizer=f=3200:t=q:w=1:g=3,equalizer=f=220:t=q:w=1:g=-1.5,acompressor=threshold=-20dB:ratio=3.5:attack=4:release=70:makeup=2', '-ar', str(SR), '-ac', '1', wav], check=True)
        x = wavfile.read(wav)[1]/32768.; ws = whisper(np.interp(np.arange(0, len(x)/SR, 1/16000), np.arange(len(x))/SR, x).astype('f4')); json.dump([len(x)/SR, ws], open(js, 'w'))
    dur, ws = json.load(open(js)); toks = l['text'].split(); ns = [norm(t) for t in toks]; T = [None]*len(toks)
    a, b = '\n'.join(ns), [w[0] for w in ws]
    for m in difflib.SequenceMatcher(None, ns, b, autojunk=False).get_matching_blocks():
        for k in range(m.size): T[m.a+k] = ws[m.b+k][1]
    c = np.cumsum([0]+[len(n)+1.5+(4 if t[-1] in '.?!' else 2 if t[-1] in ',:' else 0) for n, t in zip(ns, toks)]); c = c/c[-1]*dur     # sin coincidencia: reparto por longitud
    if T[0] is None or T[0] > .3: T[0] = 0.
    known = [k for k in range(len(T)) if T[k] is not None]
    for k in range(len(T)):
        if T[k] is None:
            lo = max(q for q in known if q < k); hi = [q for q in known if q > k]; hc, ht = (c[hi[0]], T[hi[0]]) if hi else (c[-1], dur); T[k] = T[lo]+(c[k]-c[lo])/(hc-c[lo])*(ht-T[lo])
    for k in range(1, len(T)): T[k] = max(T[k], T[k-1]+.05)
    t0 = (f0+1)/30; f1 = f0+1+int(np.ceil((dur+l['gap'])*30)); words = []; cuts = []
    for t, n, s in zip(toks, ns, T): words.append([t.replace('*', ''), round(t0+s, 3), '*' in t])
    for s in l['shots']:
        if s == 0: cuts.append(f0)
        else: cuts.append(max(cuts[-1]+8, round((t0+T[ns.index(s)])*30)-1))
    assert cuts[-1] < f1-5, (l['text'], cuts, f1)
    sfx = [[n, round((t0+T[ns.index(at)] if isinstance(at, str) else f0/30+at)+(o[0] if o else 0), 3), g] for n, at, g, *o in l['sfx']]
    lines.append(dict(text=l['text'], f0=f0, f1=f1, gap=l['gap'], cuts=cuts, words=words, sfx=sfx, quiet=l.get('quiet', 0), vo=[wav, t0], miss=sum(1 for n in ns if n not in b))); f0 = f1
json.dump(dict(id=ID, title=st['title'], music=st['music'], frames=f0, lines=lines), open(f'{OUT}/{ID}.json', 'w'), ensure_ascii=False, indent=1)
print(ID, f0, round(f0/30, 1), 's; sin alinear:', [(l['text'][:30], l['miss']) for l in lines if l['miss'] > 1])
