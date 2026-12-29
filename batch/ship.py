"""ship.py DIR... : thumbnail + public upload + metadata.md from pub.json"""
import json, subprocess, sys, os, re
S=os.path.expanduser("~/.claude/skills/youtube-studio/scripts")
for d in sys.argv[1:]:
    os.chdir("/home/user/youtube-studio/videos/"+d); p=json.load(open("pub.json"))
    if os.path.exists("published.txt"): print(d,"already"); continue
    if p.get("thumb"):   # story look: a 3D frame of one scene
        a=["python3",S+"/thumb_story.py","storyboard.json","miniatura.jpg","--scene",str(p["thumb"]["scene"]),"--at",str(p["thumb"].get("at",0.5)),"--lines",*p["lines"],"--key",p["key"]]
    else:
        a=["python3",S+"/thumb_studio.py","miniatura.jpg","--lines",*p["lines"],"--key",p["key"],"--planet",p["planet"]]
        if p["planet"]=="none": a+=["--hero",p["hero"]]
        else: a+=["--bg","stars"]
        em=p.get("emoji") or (p["hero"] if p["planet"]!="none" else None)
        if em: a+=["--emoji",em]
    subprocess.run(a,check=True,capture_output=True)
    r=subprocess.run(["python3",S+"/yt_api.py","upload",p["file"],"--title",p["title"],"--description",p["desc"],"--tags",p["tags"],"--category","27",*(["--publish-at",p["publish_at"]] if p.get("publish_at") else ["--privacy","public"]),"--language","es","--kids","false","--playlist","PLAhngMqxNbt0","--thumbnail","miniatura.jpg"],capture_output=True,text=True)
    m=re.search(r"youtu\.be/([\w-]+)",r.stdout+r.stderr)
    if not m: print(d,"FAILED",(r.stdout+r.stderr)[-400:]); sys.exit(1)
    vid=m.group(1); open("published.txt","w").write(vid+"\n")
    open("metadata.md","w").write(f"""# {d.split('-')[0]} — {p['title']}

- Estilo: {'historia en 3D con personajes 2D, solo voz de narrador (story3d)' if p.get('thumb') else 'personajes 2D en mundo 3D (world3d) + paneles'}. Gancho sin revelar el porqué; respuesta al final.
- Archivo: `{p['file']}` · Miniatura: `miniatura.jpg` (pendiente: 403 hasta verificar el canal)
- Regenerar: `python3 ~/.claude/skills/youtube-studio/scripts/make_video.py render storyboard.json -o {p['file']}`

## Publicación
- https://youtu.be/{vid} · {'programado: '+p['publish_at'] if p.get('publish_at') else 'público'} · playlist PLAhngMqxNbt0 · categoría 27 · es · no para niños
- Miniatura pendiente: `yt_api.py thumbnail {vid} videos/{d}/miniatura.jpg`
""")
    print(d, "https://youtu.be/"+vid)
