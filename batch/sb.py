"""Storyboard helpers for story-look Shorts. Use: exec(open("/home/user/youtube-studio/batch/sb.py").read())
A(who,x,z,pose) person · E(emoji,x,y,z,size) emoji billboard/3D animal · P(model,x,z) prop · S(set,actors,narr,...) scene
big(text,sub,at,scale) big caption · write(dir,scenes,pub) -> videos/dir/{storyboard,pub}.json + .queued
Lessons: no people in sea/storm/sea_night sets (use beach/night); no "burst" fx; no emoji inside big text;
smoke far back (pos [±3.6,0,13]); planes in sky at [x,4,15]; dress=False for remote places (desert, Antarctica, Iceland)."""
import json, os
V = "/home/user/youtube-studio/videos/"
def A(who, x, z=3, pose="idle", **k): d = {"who": who, "at": [x, 0, z], "pose": pose}; d.update(k); return d
def E(e, x, y, z, size=0.5, **k): d = {"emoji": e, "at": [x, y, z], "size": size}; d.update(k); return d
def P(m, x, z, **k): d = {"m": m, "at": [x, 0, z]}; d.update(k); return d
def S(set_, actors, narr, props=None, shot="push", look=(0, 1.4, 4), dist=4.6, **k):
    st = {"set": set_, "actors": [], "shot": shot, "look": list(look), "dist": dist, "props": list(props or [])}
    for a in actors:   # props passed among actors go to props
        (st["props"] if "m" in a and "who" not in a and "emoji" not in a else st["actors"]).append(a)
    if not st["props"]: del st["props"]
    for e in k.get("fx", []):
        if isinstance(e.get("at"), list): e["pos"] = e["at"]; e["at"] = 0.1
    st.update(k); return {"story": st, "narration": narr}
def big(t, s, at=0.3, scale=0.6): return {"text": t, "sub": s, "at": at, "y": 0.13, "scale": scale}
def write(d, scenes, pub):
    os.makedirs(V + d, exist_ok=True)
    json.dump({"format": "short", "look": "story", "voice": "auto", "style": {"fg": "#FFFFFF", "accent": "#FFB000"}, "scenes": scenes},
              open(V + d + "/storyboard.json", "w"), ensure_ascii=False, indent=1)
    pub.setdefault("planet", "none"); pub.setdefault("hero", ""); pub.setdefault("emoji", None); pub["file"] = "video.mp4"
    json.dump(pub, open(V + d + "/pub.json", "w"), ensure_ascii=False, indent=1)
    if not os.path.exists(V + d + "/.rendered"): open(V + d + "/.queued", "w").close()
def pub(title, desc, tags, lines, key, scene, at=0.5):
    return {"title": title, "desc": desc, "tags": tags, "lines": lines, "key": key, "thumb": {"scene": scene, "at": at}}
