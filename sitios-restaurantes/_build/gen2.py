import json, html, urllib.parse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legal import legal_page
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen.py')).read()
ns = {}; exec(src.split('CSS = """')[0], ns); PLACES = ns['PLACES']
OUT = "/home/user/youtube-studio/sitios-restaurantes"
IMGS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'imgs.json')))
EXTRA = {
 "moshicafe": dict(scene="kawaii", obj="#f4a7bf", obj2="#c9f2ea", glow="#c9f2ea", on="#ffffff",
   named=["conejo","interior","osito","matcha","torta","galleta"], rec_idx=[0,2,3,4,5], gal_idx=[0,1,2,3,4,5],
   logo="img/moshicafe-logo.jpg", hero_photos=[0,2], exp_idx=2,
   marquee=["Frappés","Matcha latte","Galletas de osito","Hecho por mujeres","Texmelucan"],
   exp=("Tu rincón dulce","Frappés con orejas, postres con carita y mucho cariño."), gal=["Hecho con cariño","Menta y rosa"]),
 "la-asuncion": dict(scene="olla", obj="#c4532c", obj2="#2f6b4f", glow="#f6d3a4", on="#ffffff",
   marquee=["Cocina poblana","Mole de la casa","Café de olla","Desayunos","Comida corrida"],
   exp=("Sabor de casa","Recetas poblanas de toda la vida, en el centro de Texmelucan."), gal=["Sazón poblano","Desde temprano"]),
 "black-cat-cafe": dict(scene="dark", obj="#141214", obj2="#1f1c1e", glow="#3b2f14", on="#141214",
   marquee=["Specialty coffee","Cold brew","Bebidas de autor","Black Cat Latte","Texmelucan"],
   exp=("Café con misterio","Bebidas de autor en un ambiente para quedarse."), gal=["Siete vidas, un café","Abierto hasta las 21:00"]),
 "bahia-43": dict(scene="copa", obj="#ffffff", obj2="#ffffff", glow="#bfe9f5", on="#ffffff",
   marquee=["Aguachiles","Cocteles","Pescado a la talla","Mariscos frescos","Micheladas"],
   exp=("El mar en Texmelucan","Mariscos frescos, salsas de la casa y buen ambiente."), gal=["Fresco del día","Sabor a costa"]),
}
WA = '<svg viewBox="0 0 24 24"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.2c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7-2.8-1.1-4.5-3.9-4.7-4.1-.1-.2-1.1-1.5-1.1-2.9s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 2c.1.2.1.4 0 .5l-.3.5-.4.4c-.1.1-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.4 2.4 1.5.3.1.5.1.6-.1l.9-1.1c.2-.3.4-.2.7-.1l1.9.9c.3.1.5.2.5.3.1.2.1.7-.1 1.4z"/></svg>'
e = html.escape
def img(slug, i):
    nm = EXTRA.get(slug, {}).get("named")
    if nm: return f"img/{slug}-{nm[i % len(nm)]}.jpg"
    loc = f"img/{slug}-{i}.jpg"
    if os.path.exists(os.path.join(OUT, loc)): return loc
    l = IMGS.get(slug, [])
    return l[i] if i < len(l) and l[i] else ""
def pic(slug, i, alt):
    u = img(slug, i)
    return f'<img src="{e(u)}" alt="{e(alt)}" loading="lazy">' if u else ''
def build(p):
    x = EXTRA[p["slug"]]; t = p["theme"]; s = p["slug"]
    digits = "".join(c for c in p["phone"] if c.isdigit())
    wa = f"https://wa.me/{digits}?text=" + urllib.parse.quote(f"Hola {p['name']}, vi su página web y quiero hacer un pedido / reservar.")
    maps = f"https://www.google.com/maps/search/?api=1&query={p['lat']},{p['lng']}"
    embed = f"https://maps.google.com/maps?q={p['lat']},{p['lng']}&z=17&output=embed"
    allitems = {n: pr for items in p["menu"].values() for n, pr in items}
    order = [0, 1, 2] if p['slug'] == 'bahia-43' else [0, 2, 1]
    recs = "".join(f'''<article class="rcard" data-tilt><div class="im">{pic(s, i, n)}{f'<span class="p">{e(allitems[n])}</span>' if n in allitems else ''}</div><h3>{e(n)}</h3><p>{e(d)}</p></article>''' for i, (n, d, _) in zip(x.get("rec_idx", order), p["recs"]))
    tabs = "".join(f'<button class="{"on" if i==0 else ""}">{e(c)}</button>' for i, c in enumerate(p["menu"]))
    lists = "".join('<div class="mlist">' + "".join(f'<div class="mitem"><span class="nm">{e(n)}</span><span class="ds"></span><span class="pr">{e(pr)}</span></div>' for n, pr in items) + '</div>' for items in p["menu"].values())
    gal = (f'<figure>{pic(s,0,p["name"])}</figure><figure class="txt">{e(x["gal"][0])}</figure>'
           f'<figure>{pic(s,1,p["name"])}</figure><figure>{pic(s,2,p["name"])}</figure>'
           f'<figure class="txt alt">★ {e(p["rating"])}<br>en Google</figure><figure>{pic(s,1,p["name"])}</figure>'
           f'<figure>{pic(s,0,p["name"])}</figure><figure class="txt">{e(x["gal"][1])}</figure>')
    if x.get("gal_idx"):
        gi = x["gal_idx"]
        gal = (f'<figure>{pic(s,gi[0],p["name"])}</figure><figure class="txt">{e(x["gal"][0])}</figure><figure>{pic(s,gi[1],p["name"])}</figure><figure>{pic(s,gi[3],p["name"])}</figure>'
               f'<figure>{pic(s,gi[4],p["name"])}</figure><figure class="txt alt">★ {e(p["rating"])}<br>en Google</figure><figure>{pic(s,gi[2],p["name"])}</figure><figure>{pic(s,gi[5],p["name"])}</figure>')
    logo = x.get("logo")
    hero_ph = ""
    if x.get("hero_photos"):
        a, b = x["hero_photos"]
        hero_ph = (f'<div class="hero-photos"><figure class="hp b">{pic(s,b,p["name"])}</figure><figure class="hp a">{pic(s,a,p["name"])}</figure>'
                   + (f'<img class="sticker" src="{logo}" alt="Logo de {e(p["name"])}">' if logo else '') + '</div>')
    hours = " · ".join(f"{d} {h}" for d, h in p["hours"])
    mq = "".join(f"<span>{e(w)}</span>" for w in x["marquee"]) * 2
    badges = "".join(f"<span>{e(b)}</span>" for b in p["badges"])
    rating_num = p["rating"].replace(",", ".")
    initials = "".join(w[0] for w in p["name"].replace("The ", "").split()[:2]).upper()
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(p['full'])} · {e(p['kind'])} en San Martín Texmelucan</title>
<meta name="description" content="{e(p['tagline'])}. {e(p['address'])}. Tel. {e(p['phone'])}.">
<meta property="og:title" content="{e(p['full'])}"><meta property="og:description" content="{e(p['tagline'])}">
<meta name="theme-color" content="{t['accent']}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family={p['fonts']}&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css">
<style>:root{{--bg:{t['bg']};--ink:{t['ink']};--accent:{t['accent']};--on-accent:{x['on']};--glow:{x['glow']};--obj:{x['obj']};--obj2:{x['obj2']};--font:{t['font']};--head:{t['head']}}}</style>
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"Restaurant","name":p['full'],"telephone":p['phone'],"address":p['address'],"geo":{"@type":"GeoCoordinates","latitude":p['lat'],"longitude":p['lng']},"aggregateRating":{"@type":"AggregateRating","ratingValue":rating_num,"bestRating":"5"}}, ensure_ascii=False)}</script>
</head><body>
<div id="loader"><div class="ln"><span>{f'<img class="llogo" src="{logo}" alt="">' if logo else e(p['name'])}</span></div><div class="bar"><i></i></div><div class="pct">0%</div></div>
<div class="progress"></div><div class="cursor"></div>
<nav><a class="logo" href="#top">{f'<img class="nlogo" src="{logo}" alt="{e(p["name"])}">' if logo else f'<b>{e(initials)}</b>{e(p["name"])}'}</a>
<ul><li><a href="#nosotros">Nosotros</a></li><li><a href="#favoritos">Favoritos</a></li><li><a href="#menu">Menú</a></li><li><a href="#visitanos">Visítanos</a></li></ul>
<a class="btn sm" href="{wa}" target="_blank" rel="noopener"><span>Pedir por WhatsApp</span></a></nav>

<header class="hero{' has-photos' if x.get('hero_photos') else ''}" id="top"><canvas id="gl" aria-hidden="true"></canvas>
<div class="hero-inner"><div class="eyebrow">{e(p['kind'])} · San Martín Texmelucan</div>
<h1 data-split>{e(p['name'])}</h1><p class="lead">{e(p['tagline'])}.</p>
<div class="ctas"><a class="btn" href="#menu"><span>Ver el menú</span></a><a class="btn ghost" href="{maps}" target="_blank" rel="noopener"><span>Cómo llegar</span></a></div>
<div class="rating"><span class="num">{e(p['rating'])}</span><div><span class="st">★★★★★</span><small>Calificación en Google Maps</small></div></div></div>
{hero_ph}<div class="scroll-hint">Scroll<i></i></div></header>

<div class="marquee"><div class="track">{mq}</div></div>

<section id="nosotros" class="about"><div class="pic">{pic(s,1,'Ambiente de '+p['name'])}<span class="chip">📍 {e(p['address'].split(',')[0])}</span></div>
<div><span class="kicker" data-r>Nosotros</span><h2 class="big" data-split>Bienvenidos a {e(p['name'])}</h2>
<p class="body" data-r>{e(p['about'])}</p><div class="badges" data-r>{badges}</div>
<div class="stats" data-r><div><b data-count="{rating_num}">0</b><small>estrellas en Google</small></div><div><b data-count="{sum(len(v) for v in p['menu'].values())}">0</b><small>opciones en el menú</small></div></div></div></section>

<section id="favoritos" class="recs"><div class="pin"><div class="head"><div><span class="kicker">Lo más pedido</span><h2 class="big">Nuestros favoritos</h2></div><p>Lo que más nos piden y el lugar donde lo disfrutas. Desliza para descubrirlo.</p></div>
<div class="track">{recs}<div class="rcard end"><a href="#menu">Ver el menú<em>completo →</em></a></div></div></div></section>

<section class="exp"><div class="stick"><div class="frame">{pic(s,x.get('exp_idx',0),p['name'])}</div><div class="txt"><h2>{e(x['exp'][0])}</h2><p>{e(x['exp'][1])}</p></div></div></section>

<section id="menu"><div class="menu-wrap"><div class="menu-head"><div><span class="kicker" data-r>Carta</span><h2 class="big" data-split>Nuestro menú</h2></div><div class="tabs" data-r>{tabs}</div></div>
{lists}<p class="note">Precios en pesos mexicanos (MXN), IVA incluido. Sujetos a cambio sin previo aviso. Imágenes ilustrativas.</p></div></section>

<section class="gal"><span class="kicker" data-r>Galería</span><h2 class="big" data-split>Así se vive {e(p['name'])}</h2><div class="stage"><div class="grid">{gal}</div></div></section>

<section id="visitanos" class="visit"><div class="vinfo"><span class="kicker" data-r>Visítanos</span><h2 class="big" data-split>Te esperamos</h2>
<div class="vrow" data-r><span class="ic">📍</span><div><small>Dirección</small><b>{e(p['address'])}</b></div></div>
<div class="vrow" data-r><span class="ic">🕘</span><div><small>Horario</small><b>{e(hours)}</b></div></div>
<div class="vrow" data-r><span class="ic">📞</span><div><small>Teléfono</small><b><a href="tel:+{digits}">{e(p['phone'])}</a></b></div></div>
<div class="ctas" data-r><a class="btn" href="tel:+{digits}"><span>Llamar ahora</span></a><a class="btn ghost" href="{maps}" target="_blank" rel="noopener"><span>Abrir en Google Maps</span></a></div></div>
<div class="map" data-r><div class="map-ph"><span>📍</span><p>{e(p['address'])}</p><button class="btn" data-map="{embed}"><span>Ver mapa</span></button><small>Al ver el mapa se carga Google Maps. <a href="{s}-privacidad.html#cookies">Más información</a></small></div></div></section>

<footer><div class="huge">{e(p['name'])} ✦ {e(p['name'])}</div><div class="row"><span>© 2026 {e(p['full'])} · San Martín Texmelucan, Puebla</span><span><a href="{s}-privacidad.html#privacidad">Aviso de privacidad</a> · <a href="{s}-privacidad.html#terminos">Términos y condiciones</a> · <a href="{s}-privacidad.html#cookies">Cookies</a></span><span><a href="tel:+{digits}">{e(p['phone'])}</a></span></div></footer>
<div class="cookie" hidden><p>Usamos solo lo necesario para que el sitio funcione (tipos de letra y, si lo pides, el mapa de Google). <a href="{s}-privacidad.html#cookies">Política de cookies</a> · <a href="{s}-privacidad.html#privacidad">Aviso de privacidad</a></p><button class="btn sm"><span>Entendido</span></button></div>
<a class="wa" href="{wa}" target="_blank" rel="noopener" aria-label="Escríbenos por WhatsApp">{WA}</a>
<div class="demo">Vista previa · Propuesta de sitio web para {e(p['full'])} · Fotos, menú y precios de ejemplo</div>
<script>window.SITE={{scene:"{x['scene']}"}};</script>
<script src="assets/vendor.js"></script><script src="assets/site.js"></script>
</body></html>"""
for p in PLACES:
    open(f"{OUT}/{p['slug']}.html", "w").write(build(p))
    d = "".join(c for c in p["phone"] if c.isdigit())
    open(f"{OUT}/{p['slug']}-privacidad.html", "w").write(legal_page(p, EXTRA[p['slug']], d, ''))
print("ok")
