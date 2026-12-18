#!/usr/bin/env python3
"""YouTube Data/Analytics API client for managing your own channel (OAuth, no Google libraries).

Credentials (first found wins):
  client:  env YT_CLIENT_ID + YT_CLIENT_SECRET, or ~/.config/youtube-studio/client.json
           (the JSON downloaded from Google Cloud, either {"installed":{...}} or flat)
  token:   env YT_REFRESH_TOKEN, or ~/.config/youtube-studio/token.json (written by `auth`)
"""
import argparse, json, os, sys, time, mimetypes
import requests

CFG = os.path.expanduser(os.environ.get("YT_STUDIO_CONFIG", "~/.config/youtube-studio"))
API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"
ANALYTICS = "https://youtubeanalytics.googleapis.com/v2/reports"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPES_FULL = ["https://www.googleapis.com/auth/youtube.force-ssl",
               "https://www.googleapis.com/auth/youtube.upload",
               "https://www.googleapis.com/auth/yt-analytics.readonly"]
SCOPES_DEVICE = ["https://www.googleapis.com/auth/youtube"]

def out(x): print(json.dumps(x, ensure_ascii=False, indent=2))
def die(msg): sys.exit(f"error: {msg}")

def client():
    if os.environ.get("YT_CLIENT_ID"):
        return os.environ["YT_CLIENT_ID"], os.environ.get("YT_CLIENT_SECRET", "")
    p = os.path.join(CFG, "client.json")
    if not os.path.exists(p): die(f"no OAuth client: put the Google Cloud JSON at {p} (see references/setup-google.md)")
    c = json.load(open(p)); c = c.get("installed") or c.get("web") or c
    return c["client_id"], c.get("client_secret", "")

def save_token(tok):
    os.makedirs(CFG, exist_ok=True)
    p = os.path.join(CFG, "token.json")
    with open(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f: json.dump(tok, f)

_access = None
def access_token():
    global _access
    if _access and _access[1] > time.time() + 60: return _access[0]
    rt = os.environ.get("YT_REFRESH_TOKEN")
    if not rt:
        p = os.path.join(CFG, "token.json")
        if not os.path.exists(p): die("not authorized yet: run `yt_api.py auth`")
        rt = json.load(open(p)).get("refresh_token")
    cid, sec = client()
    r = requests.post(TOKEN_URL, data={"client_id": cid, "client_secret": sec, "refresh_token": rt, "grant_type": "refresh_token"})
    if r.status_code != 200: die(f"token refresh failed ({r.status_code}): {r.text[:300]} -> run `auth` again")
    j = r.json(); _access = (j["access_token"], time.time() + j.get("expires_in", 3600))
    return _access[0]

def call(method, url, params=None, body=None, **kw):
    h = {"Authorization": f"Bearer {access_token()}", **kw.pop("headers", {})}
    r = requests.request(method, url, params=params, json=body, headers=h, **kw)
    if r.status_code >= 400:
        try: e = r.json()["error"]; die(f"{r.status_code} {e.get('message')} {[x.get('reason') for x in e.get('errors', [])]}")
        except (ValueError, KeyError): die(f"{r.status_code} {r.text[:400]}")
    return r.json() if r.text else {}

# ---------- auth ----------
def cmd_auth(a):
    cid, sec = client()
    if a.manual:
        scopes = " ".join(SCOPES_FULL); redirect = "http://localhost"
        url = requests.Request("GET", "https://accounts.google.com/o/oauth2/v2/auth", params={
            "client_id": cid, "redirect_uri": redirect, "response_type": "code", "scope": scopes,
            "access_type": "offline", "prompt": "consent"}).prepare().url
        print("1) Open this URL, sign in with the channel's account and allow access:\n" + url)
        print("2) The browser then fails to load a 'localhost' page. That's expected: copy its full address.")
        code = a.code or input("3) Paste that address (or just the code) here: ").strip()
        if "code=" in code: code = requests.utils.unquote(code.split("code=")[1].split("&")[0])
        r = requests.post(TOKEN_URL, data={"client_id": cid, "client_secret": sec, "code": code,
                                           "redirect_uri": redirect, "grant_type": "authorization_code"})
    else:
        r = requests.post("https://oauth2.googleapis.com/device/code", data={"client_id": cid, "scope": " ".join(SCOPES_DEVICE)})
        if r.status_code != 200: die(f"device flow refused ({r.text[:300]}). Use a 'TVs and Limited Input' client, or `auth --manual`.")
        d = r.json()
        print(f"Open {d['verification_url']} on any device and enter the code:  {d['user_code']}", flush=True)
        interval, deadline = d.get("interval", 5), time.time() + d.get("expires_in", 1800)
        while time.time() < deadline:
            time.sleep(interval)
            r = requests.post(TOKEN_URL, data={"client_id": cid, "client_secret": sec, "device_code": d["device_code"],
                                               "grant_type": "urn:ietf:params:oauth:grant-type:device_code"})
            err = r.json().get("error") if r.status_code != 200 else None
            if err == "authorization_pending": continue
            if err == "slow_down": interval += 5; continue
            break
    if r.status_code != 200: die(f"authorization failed: {r.text[:300]}")
    tok = r.json(); save_token({"refresh_token": tok["refresh_token"], "scope": tok.get("scope")})
    print("authorized; scopes:", tok.get("scope"))
    cmd_channel(a)

# ---------- channel / videos ----------
def my_channel():
    items = call("GET", f"{API}/channels", {"part": "snippet,statistics,contentDetails,brandingSettings", "mine": "true"}).get("items")
    if not items: die("this Google account has no YouTube channel yet: create one at youtube.com first")
    return items[0]

def cmd_channel(a):
    c = my_channel()
    out({"id": c["id"], "title": c["snippet"]["title"], "handle": c["snippet"].get("customUrl"),
         "description": c["snippet"].get("description"), **c["statistics"],
         "uploads_playlist": c["contentDetails"]["relatedPlaylists"]["uploads"]})

def cmd_channel_update(a):
    c = my_channel(); b = c["brandingSettings"]; ch = b.setdefault("channel", {})
    if a.description is not None: ch["description"] = a.description
    if a.keywords is not None: ch["keywords"] = a.keywords
    if a.country: ch["country"] = a.country
    out(call("PUT", f"{API}/channels", {"part": "brandingSettings"}, {"id": c["id"], "brandingSettings": b})["brandingSettings"])

def cmd_uploads(a):
    pl = my_channel()["contentDetails"]["relatedPlaylists"]["uploads"]
    ids = [i["contentDetails"]["videoId"] for i in call("GET", f"{API}/playlistItems",
           {"part": "contentDetails", "playlistId": pl, "maxResults": min(a.n, 50)}).get("items", [])]
    cmd_stats(argparse.Namespace(ids=ids)) if ids else out([])

def cmd_stats(a):
    items = call("GET", f"{API}/videos", {"part": "snippet,statistics,status,contentDetails", "id": ",".join(a.ids)}).get("items", [])
    out([{"id": v["id"], "title": v["snippet"]["title"], "published": v["snippet"].get("publishedAt"),
          "privacy": v["status"]["privacyStatus"], "publish_at": v["status"].get("publishAt"),
          "upload_status": v["status"].get("uploadStatus"), "duration": v["contentDetails"]["duration"],
          **v.get("statistics", {})} for v in items])

def video_body(a, existing=None):
    sn = (existing or {}).get("snippet", {"categoryId": "22"})
    st = (existing or {}).get("status", {"privacyStatus": "private", "selfDeclaredMadeForKids": False})
    for k, v in (("title", a.title), ("description", a.description), ("categoryId", a.category), ("defaultLanguage", a.language)):
        if v is not None: sn[k] = v
    if a.tags is not None: sn["tags"] = [t.strip() for t in a.tags.split(",") if t.strip()]
    if a.privacy:
        st["privacyStatus"] = a.privacy
        if a.privacy != "private": st.pop("publishAt", None)   # publishing now cancels the schedule
    if a.publish_at: st["privacyStatus"], st["publishAt"] = "private", a.publish_at
    if a.kids is not None: st["selfDeclaredMadeForKids"] = a.kids
    if a.ai is not None: st["containsSyntheticMedia"] = a.ai
    sn.pop("thumbnails", None); sn.pop("localized", None)
    return {"snippet": sn, "status": st}

def cmd_upload(a):
    if not a.title: die("--title is required")
    body = video_body(a); size = os.path.getsize(a.file)
    mime = mimetypes.guess_type(a.file)[0] or "video/mp4"
    r = requests.post(f"{UPLOAD}/videos", params={"uploadType": "resumable", "part": "snippet,status"}, json=body,
                      headers={"Authorization": f"Bearer {access_token()}", "X-Upload-Content-Type": mime,
                               "X-Upload-Content-Length": str(size)})
    if r.status_code >= 400: die(f"{r.status_code} {r.text[:500]}")
    loc, chunk, pos = r.headers["Location"], 8 * 1024 * 1024, 0
    with open(a.file, "rb") as f:
        while True:
            f.seek(pos); data = f.read(chunk)
            r = requests.put(loc, data=data, headers={"Authorization": f"Bearer {access_token()}",
                             "Content-Range": f"bytes {pos}-{pos + len(data) - 1}/{size}"})
            if r.status_code in (200, 201): break
            if r.status_code == 308:
                rng = r.headers.get("Range"); pos = int(rng.split("-")[1]) + 1 if rng else 0
                print(f"uploaded {pos * 100 // size}%", file=sys.stderr); continue
            die(f"upload failed {r.status_code}: {r.text[:400]}")
    v = r.json(); print(f"uploaded: https://youtu.be/{v['id']}", file=sys.stderr)
    if a.thumbnail:
        try: set_thumbnail(v["id"], a.thumbnail)
        except SystemExit: print("thumbnail not set (verify the channel at youtube.com/verify); continuing", file=sys.stderr)
    if a.captions: upload_captions(v["id"], a.captions, a.language or "es")
    if a.playlist: call("POST", f"{API}/playlistItems", {"part": "snippet"}, {"snippet": {"playlistId": a.playlist, "resourceId": {"kind": "youtube#video", "videoId": v["id"]}}})
    out({"id": v["id"], "url": f"https://youtu.be/{v['id']}", "privacy": v["status"]["privacyStatus"],
         "publish_at": v["status"].get("publishAt"),
         "note": "Videos uploaded by unverified API projects stay private until the project passes Google's audit."})

def cmd_update(a):
    items = call("GET", f"{API}/videos", {"part": "snippet,status", "id": a.id}).get("items")
    if not items: die("video not found")
    body = {"id": a.id, **video_body(a, items[0])}
    v = call("PUT", f"{API}/videos", {"part": "snippet,status"}, body)
    out({"id": v["id"], "title": v["snippet"]["title"], "privacy": v["status"]["privacyStatus"], "publish_at": v["status"].get("publishAt")})

def set_thumbnail(vid, path):
    mime = mimetypes.guess_type(path)[0] or "image/jpeg"
    return call("POST", f"{UPLOAD}/thumbnails/set", {"videoId": vid}, data=open(path, "rb").read(), headers={"Content-Type": mime})

def cmd_thumbnail(a): out(set_thumbnail(a.id, a.file))

def upload_captions(vid, path, lang, name=""):
    meta = json.dumps({"snippet": {"videoId": vid, "language": lang, "name": name}})
    b = "yt-studio-boundary"
    data = (f"--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
            f"--{b}\r\nContent-Type: application/octet-stream\r\n\r\n").encode() + open(path, "rb").read() + f"\r\n--{b}--".encode()
    return call("POST", f"{UPLOAD}/captions", {"part": "snippet", "uploadType": "multipart"}, data=data,
                headers={"Content-Type": f"multipart/related; boundary={b}"})

def cmd_captions(a): out(upload_captions(a.id, a.file, a.lang, a.name)["snippet"])

def cmd_delete_video(a):
    if not a.yes: die("deleting a video is permanent: re-run with --yes once the user confirmed")
    call("DELETE", f"{API}/videos", {"id": a.id}); out({"deleted": a.id})

# ---------- comments ----------
def cmd_comments(a):
    p = {"part": "snippet,replies", "maxResults": min(a.n, 100), "order": a.order, "textFormat": "plainText"}
    if a.video: p["videoId"] = a.video
    else: p["allThreadsRelatedToChannelId"] = my_channel()["id"]
    if a.held: p["moderationStatus"] = "heldForReview"
    me = None; res = []
    for t in call("GET", f"{API}/commentThreads", p).get("items", []):
        top = t["snippet"]["topLevelComment"]["snippet"]
        replies = [r["snippet"] for r in t.get("replies", {}).get("comments", [])]
        if a.unanswered:
            me = me or my_channel()["id"]
            if any(r.get("authorChannelId", {}).get("value") == me for r in replies): continue
            if top.get("authorChannelId", {}).get("value") == me: continue
        res.append({"comment_id": t["id"], "video": t["snippet"].get("videoId"), "author": top["authorDisplayName"],
                    "text": top["textDisplay"], "likes": top.get("likeCount"), "published": top["publishedAt"],
                    "replies": [{"author": r["authorDisplayName"], "text": r["textDisplay"]} for r in replies]})
    out(res)

def cmd_reply(a):
    c = call("POST", f"{API}/comments", {"part": "snippet"}, {"snippet": {"parentId": a.comment_id, "textOriginal": a.text}})
    out({"reply_id": c["id"], "text": c["snippet"]["textOriginal"]})

def cmd_comment(a):
    t = call("POST", f"{API}/commentThreads", {"part": "snippet"},
             {"snippet": {"videoId": a.video, "topLevelComment": {"snippet": {"textOriginal": a.text}}}})
    out({"comment_id": t["id"]})

def cmd_moderate(a):
    p = {"id": ",".join(a.ids), "moderationStatus": a.status}
    if a.ban: p["banAuthor"] = "true"
    call("POST", f"{API}/comments/setModerationStatus", p); out({"moderated": a.ids, "status": a.status})

def cmd_delete_comment(a): call("DELETE", f"{API}/comments", {"id": a.id}); out({"deleted": a.id})

# ---------- playlists ----------
def cmd_playlists(a):
    out([{"id": p["id"], "title": p["snippet"]["title"], "videos": p["contentDetails"]["itemCount"]}
         for p in call("GET", f"{API}/playlists", {"part": "snippet,contentDetails", "mine": "true", "maxResults": 50}).get("items", [])])

def cmd_playlist_create(a):
    p = call("POST", f"{API}/playlists", {"part": "snippet,status"},
             {"snippet": {"title": a.title, "description": a.description or ""}, "status": {"privacyStatus": a.privacy}})
    out({"id": p["id"], "title": p["snippet"]["title"]})

def cmd_playlist_add(a):
    call("POST", f"{API}/playlistItems", {"part": "snippet"},
         {"snippet": {"playlistId": a.playlist, "resourceId": {"kind": "youtube#video", "videoId": a.video}}})
    out({"added": a.video, "playlist": a.playlist})

# ---------- analytics ----------
def cmd_analytics(a):
    end = time.strftime("%Y-%m-%d"); start = time.strftime("%Y-%m-%d", time.localtime(time.time() - a.days * 86400))
    p = {"ids": "channel==MINE", "startDate": start, "endDate": end,
         "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,subscribersGained,subscribersLost"}
    if a.by == "video": p.update(dimensions="video", sort="-views", maxResults=a.n)
    elif a.by == "day": p.update(dimensions="day", sort="day")
    elif a.by:  # friendly aliases for the Analytics API dimension names
        dim = {"trafficSourceType": "insightTrafficSourceType", "traffic": "insightTrafficSourceType",
               "device": "deviceType"}.get(a.by, a.by)
        p.update(dimensions=dim, sort="-views")
        if dim == "country": p.update(maxResults=a.n)  # the other reports reject maxResults
        else: p["metrics"] = "views,estimatedMinutesWatched"  # all that traffic/device reports accept
    if a.video: p["filters"] = f"video=={a.video}"
    r = call("GET", ANALYTICS, p); cols = [h["name"] for h in r.get("columnHeaders", [])]
    out([dict(zip(cols, row)) for row in r.get("rows", [])])

# ---------- CLI ----------
P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
S = P.add_subparsers(dest="cmd", required=True)
def sub(name, fn, help=""):
    s = S.add_parser(name, help=help); s.set_defaults(fn=fn); return s
def video_args(s, upload=False):
    s.add_argument("--title"); s.add_argument("--description"); s.add_argument("--tags", help="comma-separated")
    s.add_argument("--category", help="22 People&Blogs, 27 Education, 24 Entertainment, 28 Science&Tech, 10 Music, 20 Gaming")
    s.add_argument("--privacy", choices=["private", "unlisted", "public"]); s.add_argument("--language")
    s.add_argument("--publish-at", help="RFC3339 UTC time to go public, e.g. 2027-01-05T15:00:00Z")
    s.add_argument("--kids", type=lambda x: x.lower() in ("1", "true", "yes"), default=None, help="made for kids: true/false")
    s.add_argument("--ai", type=lambda x: x.lower() in ("1", "true", "yes"), default=None, help="declare realistic altered/synthetic content: true/false")

s = sub("auth", cmd_auth, "authorize access to your channel"); s.add_argument("--manual", action="store_true"); s.add_argument("--code")
sub("channel", cmd_channel, "show your channel")
s = sub("channel-update", cmd_channel_update); s.add_argument("--description"); s.add_argument("--keywords"); s.add_argument("--country")
s = sub("uploads", cmd_uploads, "your latest videos with stats"); s.add_argument("-n", type=int, default=20)
s = sub("stats", cmd_stats); s.add_argument("ids", nargs="+")
s = sub("upload", cmd_upload, "upload a video"); s.add_argument("file"); video_args(s)
s.add_argument("--thumbnail"); s.add_argument("--captions", help=".srt file"); s.add_argument("--playlist")
s = sub("update", cmd_update, "edit a video's metadata/privacy"); s.add_argument("id"); video_args(s)
s = sub("thumbnail", cmd_thumbnail); s.add_argument("id"); s.add_argument("file")
s = sub("captions", cmd_captions); s.add_argument("id"); s.add_argument("file"); s.add_argument("--lang", default="es"); s.add_argument("--name", default="")
s = sub("delete-video", cmd_delete_video); s.add_argument("id"); s.add_argument("--yes", action="store_true")
s = sub("comments", cmd_comments, "list comment threads"); s.add_argument("--video"); s.add_argument("-n", type=int, default=20)
s.add_argument("--order", choices=["time", "relevance"], default="time"); s.add_argument("--unanswered", action="store_true"); s.add_argument("--held", action="store_true")
s = sub("reply", cmd_reply); s.add_argument("comment_id"); s.add_argument("text")
s = sub("comment", cmd_comment, "post a top-level comment"); s.add_argument("video"); s.add_argument("text")
s = sub("moderate", cmd_moderate); s.add_argument("ids", nargs="+"); s.add_argument("--status", choices=["published", "heldForReview", "rejected"], required=True); s.add_argument("--ban", action="store_true")
s = sub("delete-comment", cmd_delete_comment); s.add_argument("id")
sub("playlists", cmd_playlists)
s = sub("playlist-create", cmd_playlist_create); s.add_argument("title"); s.add_argument("--description"); s.add_argument("--privacy", default="public", choices=["private", "unlisted", "public"])
s = sub("playlist-add", cmd_playlist_add); s.add_argument("playlist"); s.add_argument("video")
s = sub("analytics", cmd_analytics, "channel analytics"); s.add_argument("--days", type=int, default=28)
s.add_argument("--by", help="video | day | country | trafficSourceType (traffic) | deviceType (device)"); s.add_argument("--video"); s.add_argument("-n", type=int, default=10)

if __name__ == "__main__":
    a = P.parse_args(); a.fn(a)
