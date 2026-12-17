#!/usr/bin/env python3
"""YouTube helper: transcripts, info, search, channel/playlist. No API key."""
import argparse, glob, json, os, re, sys, tempfile
import yt_dlp

def vid(s):
    m = re.search(r'(?:v=|youtu\.be/|shorts/|embed/|live/)([\w-]{11})', s)
    return m.group(1) if m else s

def ydl(url, n=None, **kw):
    o = {'quiet': True, 'noprogress': True, 'no_warnings': True, 'skip_download': True, **kw}
    if n: o['playlistend'] = n
    with yt_dlp.YoutubeDL(o) as y: return y.extract_info(url, download=not o['skip_download'] or 'writesubtitles' in o)

def subs(v, langs):
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        return [(x.start, x.text) for x in YouTubeTranscriptApi().fetch(v, languages=langs)]
    except Exception as e:
        print(f"(transcript API failed: {type(e).__name__}; using yt-dlp)", file=sys.stderr)
    d = tempfile.mkdtemp()
    for lang in langs:
        ydl(f"https://www.youtube.com/watch?v={v}", writesubtitles=True, writeautomaticsubtitles=True,
            subtitleslangs=[lang, f'{lang}-orig'], subtitlesformat='json3', ignoreerrors=True,
            outtmpl=os.path.join(d, 's.%(ext)s'))
        for f in sorted(glob.glob(os.path.join(d, '*.json3')))[:1]:
            ev = json.load(open(f)).get('events', [])
            txt = lambda e: ' '.join(''.join(x.get('utf8', '') for x in e.get('segs', [])).split())
            return [(e.get('tStartMs', 0) / 1000, txt(e)) for e in ev if txt(e)]
    raise RuntimeError(f"no subtitles for {langs}")

def entries(i):
    for e in i.get('entries') or []:
        print(json.dumps({k: e.get(k) for k in ('id', 'title', 'channel', 'duration', 'view_count', 'url')}, ensure_ascii=False))

def main(a):
    t, flat = a.target, {'extract_flat': 'in_playlist'}
    if a.cmd == 'transcript':
        for s, txt in subs(vid(t), a.lang.split(',')):
            print(f"[{int(s)//60:02d}:{int(s)%60:02d}] {txt}" if a.timestamps else txt)
    elif a.cmd == 'info':
        i = ydl(f"https://www.youtube.com/watch?v={vid(t)}")
        ks = ('id', 'title', 'channel', 'channel_id', 'upload_date', 'duration', 'view_count', 'like_count', 'description', 'tags', 'chapters')
        print(json.dumps({k: i.get(k) for k in ks}, ensure_ascii=False, indent=2))
    elif a.cmd == 'search': entries(ydl(f"ytsearch{a.n}:{t}", **flat))
    elif a.cmd == 'channel':
        entries(ydl(t if t.startswith('http') else f"https://www.youtube.com/@{t.lstrip('@')}/videos", a.n, **flat))
    elif a.cmd == 'playlist':
        entries(ydl(t if t.startswith('http') else f"https://www.youtube.com/playlist?list={t}", a.n, **flat))

p = argparse.ArgumentParser()
p.add_argument('cmd', choices=['transcript', 'info', 'search', 'channel', 'playlist'])
p.add_argument('target')
p.add_argument('-n', type=int, default=10, help='max results')
p.add_argument('--lang', default='es,en', help='transcript language preference')
p.add_argument('--timestamps', action='store_true')
try: main(p.parse_args())
except Exception as e: sys.exit(f"error: {type(e).__name__}: {e}")
