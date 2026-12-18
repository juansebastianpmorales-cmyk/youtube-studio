import json, html, urllib.parse, os
OUT = "/home/user/youtube-studio/sitios-restaurantes"

ART = {
"cup": '<svg viewBox="0 0 200 200"><path d="M70 40c0-12 14-12 14-24M100 40c0-12 14-12 14-24M130 40c0-12 14-12 14-24" stroke="var(--c3)" stroke-width="6" fill="none" stroke-linecap="round"/><path d="M40 70h120v50a50 50 0 0 1-50 50h-20a50 50 0 0 1-50-50z" fill="var(--c1)"/><path d="M160 85h10a22 22 0 0 1 0 44h-14" stroke="var(--c1)" stroke-width="12" fill="none"/><ellipse cx="100" cy="72" rx="60" ry="10" fill="var(--c2)"/><path d="M85 72c10-8 20 8 30 0" stroke="var(--c3)" stroke-width="4" fill="none"/></svg>',
"cake": '<svg viewBox="0 0 200 200"><rect x="40" y="95" width="120" height="70" rx="12" fill="var(--c1)"/><path d="M40 115c15 12 25-12 40 0s25-12 40 0 25-12 40 0" stroke="var(--c3)" stroke-width="10" fill="none"/><rect x="95" y="60" width="10" height="35" rx="4" fill="var(--c2)"/><path d="M100 40c8 8 8 16 0 20-8-4-8-12 0-20z" fill="#f6b73c"/></svg>',
"leaf": '<svg viewBox="0 0 200 200"><circle cx="100" cy="100" r="62" fill="var(--c2)"/><path d="M100 40c30 30 30 90 0 120-30-30-30-90 0-120z" fill="var(--c1)"/><path d="M100 50v100" stroke="var(--c3)" stroke-width="5"/></svg>',
"cat": '<svg viewBox="0 0 200 200"><path d="M55 160c-10-40 0-80 45-80s55 40 45 80z" fill="var(--c1)"/><circle cx="100" cy="72" r="34" fill="var(--c1)"/><path d="M70 50l-6-30 26 18zM130 50l6-30-26 18z" fill="var(--c1)"/><ellipse cx="88" cy="70" rx="6" ry="9" fill="var(--c3)"/><ellipse cx="112" cy="70" rx="6" ry="9" fill="var(--c3)"/><path d="M145 150c30 0 35-30 15-40" stroke="var(--c1)" stroke-width="10" fill="none" stroke-linecap="round"/></svg>',
"plate": '<svg viewBox="0 0 200 200"><circle cx="100" cy="105" r="70" fill="var(--c2)"/><circle cx="100" cy="105" r="50" fill="var(--c1)"/><path d="M70 100c10-20 50-20 60 0-10 18-50 18-60 0z" fill="var(--c3)"/><path d="M20 40v60M30 40v60M25 100v70M180 40c-15 10-15 50 0 60v70" stroke="var(--c1)" stroke-width="6" stroke-linecap="round" fill="none"/></svg>',
"pot": '<svg viewBox="0 0 200 200"><path d="M40 90h120l-10 60a20 20 0 0 1-20 16H70a20 20 0 0 1-20-16z" fill="var(--c1)"/><rect x="30" y="80" width="140" height="14" rx="7" fill="var(--c2)"/><path d="M75 65c0-12 10-12 10-24M105 65c0-12 10-12 10-24" stroke="var(--c3)" stroke-width="5" fill="none" stroke-linecap="round"/><path d="M55 115h90" stroke="var(--c3)" stroke-width="5" stroke-dasharray="8 8"/></svg>',
"fish": '<svg viewBox="0 0 200 200"><path d="M30 100c30-40 90-40 120 0-30 40-90 40-120 0z" fill="var(--c1)"/><path d="M150 100l30-25v50z" fill="var(--c1)"/><circle cx="60" cy="95" r="6" fill="var(--c3)"/><path d="M90 80c8 12 8 28 0 40M110 78c8 14 8 30 0 44" stroke="var(--c2)" stroke-width="4" fill="none"/></svg>',
"shrimp": '<svg viewBox="0 0 200 200"><path d="M150 60a60 60 0 1 0-20 95" stroke="var(--c1)" stroke-width="34" fill="none" stroke-linecap="round"/><path d="M128 150l25 20M128 150l30 5" stroke="var(--c1)" stroke-width="8" stroke-linecap="round"/><circle cx="148" cy="62" r="5" fill="var(--c3)"/><path d="M155 55c20-20 30-20 40-25" stroke="var(--c3)" stroke-width="3" fill="none"/></svg>',
"wave": '<svg viewBox="0 0 200 200"><circle cx="140" cy="60" r="24" fill="#f6b73c"/><path d="M0 120c25-20 50 20 75 0s50 20 75 0 50 20 75 0v80H0z" fill="var(--c1)"/><path d="M0 145c25-20 50 20 75 0s50 20 75 0 50 20 75 0v80H0z" fill="var(--c2)"/></svg>',
}

PLACES = [
{
 "slug":"moshicafe", "name":"MoshiCafe", "full":"MoshiCafe Cafetería", "kind":"Cafetería",
 "tagline":"Frappés kawaii, matcha y postres hechos con cariño en el centro de Texmelucan",
 "about":"MoshiCafe es una cafetería del centro de San Martín Texmelucan, hecha por mujeres y abierta a todas las personas. Nuestros clientes vienen por la variedad de frappés y bebidas calientes, y se quedan por los detalles: galletas de conejito y osito, postres y un rincón menta y rosa para disfrutar.",
 "rating":"5,0", "address":"Florencio Espinosa Ote. 214, Col. Centro, 74000 San Martín Texmelucan, Pue.",
 "phone":"+52 222 425 0408", "hours":[("Viernes","9:00 – 20:00")],
 "lat":19.283442, "lng":-98.4326501, "badges":["Negocio de mujeres","Amigable LGBTQ+","Calificación 5,0 en Google"],
 "theme":{"bg":"#fff7fa","ink":"#4a2650","c1":"#f4a7bf","c2":"#c9f2ea","c3":"#4a2650","accent":"#e0568a","font":"'Quicksand', system-ui, sans-serif","head":"'Fredoka', 'Quicksand', sans-serif"},
 "fonts":"Fredoka:wght@500;700&family=Quicksand:wght@400;600",
 "art":["cup","cake","leaf","cup"],
 "recs":[("Frappé conejito","Frappé cremoso con chocolate y nuestra galleta de conejito.","cup"),("Frappé osito","Frappé con su galleta de osito, el favorito para la foto.","cup"),("Matcha latte","Té verde matcha con leche, frío y perfecto para la tarde.","leaf"),("Tortas para el brunch","Pan crujiente, bien servidas, para acompañar tu bebida.","cake"),("Postres de la casa","Galletas y pancakes de osito para pedir solos o para llevar.","cake")],
 "menu":{"Frappés":[("Frappé conejito","$75"),("Frappé osito","$75"),("Frappé de galleta","$70"),("Frappé moka","$70"),("Frappé de fresa","$70")],
         "Calientes y matcha":[("Americano","$40"),("Capuchino","$55"),("Latte","$58"),("Matcha latte","$70"),("Chocolate caliente","$55")],
         "Para comer":[("Torta de la casa","$75"),("Pancakes de osito","$65"),("Galleta grande","$35"),("Pastel del día","$60")]},
},
{
 "slug":"la-asuncion", "name":"La Asunción", "full":"La Asunción Restaurante", "kind":"Restaurante · Cafetería",
 "tagline":"Cocina casera poblana y café de olla, a unos pasos del centro",
 "about":"La Asunción es un restaurante y cafetería del centro de San Martín Texmelucan, con calificación de 4,9 en Google. Desayunos, comida corrida y café, con el sazón de casa.",
 "rating":"4,9", "address":"Col. Centro, 74000 San Martín Texmelucan, Pue. (Plus Code 7HM8+F7)",
 "phone":"+52 248 162 1535", "hours":[("Viernes","8:00 – 20:00")],
 "lat":19.2836518, "lng":-98.4343404, "badges":["Calificación 4,9 en Google","Desayunos y comidas","Centro de Texmelucan"],
 "theme":{"bg":"#fbf3e6","ink":"#3a2418","c1":"#c4532c","c2":"#f2c48d","c3":"#2f6b4f","accent":"#b0401c","font":"'Lora', Georgia, serif","head":"'Playfair Display', Georgia, serif"},
 "fonts":"Playfair+Display:wght@600;800&family=Lora:wght@400;600",
 "art":["pot","plate","cup","pot"],
 "recs":[("Chilaquiles de la casa","Verdes o rojos, con pollo, crema, queso y frijoles.","plate"),("Mole poblano","Pieza de pollo bañada en mole, con arroz y tortillas.","pot"),("Nuestro comedor","Un espacio familiar con el sabor y la calidez de Puebla.","cup")],
 "menu":{"Desayunos":[("Chilaquiles verdes o rojos","$95"),("Huevos al gusto","$85"),("Enchiladas suizas","$110"),("Molletes","$75")],
         "Comida":[("Comida corrida (sopa, guisado, agua)","$110"),("Mole poblano","$140"),("Chiles en nogada (temporada)","$210"),("Milanesa con papas","$130")],
         "Bebidas":[("Café de olla","$35"),("Chocolate caliente","$45"),("Agua del día","$30"),("Jugo natural","$40")]},
},
{
 "slug":"black-cat-cafe", "name":"The Black Cat Café", "full":"The Black Cat Café", "kind":"Cafetería",
 "tagline":"Café de especialidad con un toque misterioso",
 "about":"The Black Cat Café es una cafetería con 4,8 estrellas en Google, en la calle Libertad Sur de San Martín Texmelucan. Café bien hecho, bebidas de autor y un ambiente para quedarse.",
 "rating":"4,8", "address":"Libertad Sur 207b, Col. Los Dicios, 74080 San Martín Texmelucan, Pue.",
 "phone":"+52 248 177 9988", "hours":[("Viernes","9:00 – 21:00")],
 "lat":19.2812037, "lng":-98.4367499, "badges":["Calificación 4,8 en Google","Café de especialidad","Bebidas de autor"],
 "theme":{"bg":"#141214","ink":"#f3eee6","c1":"#0c0b0c","c2":"#6b5426","c3":"#e9b949","accent":"#e9b949","font":"'Inter', system-ui, sans-serif","head":"'Space Grotesk', 'Inter', sans-serif"},
 "fonts":"Space+Grotesk:wght@500;700&family=Inter:wght@400;600",
 "art":["cat","cup","cake","cat"],
 "recs":[("Black Cat Latte","Latte con carbón activado y vainilla: la bebida de la casa.","cat"),("Cold brew y cheesecake","Café extraído en frío 18 horas, con cheesecake de frutos rojos.","cup"),("Nuestro espacio","Luz cálida, buena música y el mejor lugar para quedarse.","cake")],
 "menu":{"Espresso bar":[("Espresso","$38"),("Americano","$42"),("Flat white","$58"),("Capuchino","$56"),("Latte","$60")],
         "De la casa":[("Black Cat Latte","$72"),("Cold brew","$60"),("Affogato","$70"),("Chocolate oscuro","$60")],
         "Postres y snacks":[("Cheesecake","$70"),("Brownie","$50"),("Panini","$85"),("Croissant","$45")]},
},
{
 "slug":"bahia-43", "name":"Bahía 43", "full":"Bahía 43", "kind":"Marisquería",
 "tagline":"Mariscos frescos en el corazón de Texmelucan",
 "about":"Bahía 43 es una marisquería del centro de San Martín Texmelucan, en Independencia Sur, con 4,5 estrellas en Google. Cocteles, aguachiles, pescados y todo el sabor del mar sin salir de Puebla.",
 "rating":"4,5", "address":"C. Independencia Sur 202, Altos 1, Col. Centro, 74000 San Martín Texmelucan, Pue.",
 "phone":"+52 248 101 4552", "hours":[("Viernes","8:00 – 20:00")],
 "lat":19.2817515, "lng":-98.4352483, "badges":["Calificación 4,5 en Google","Mariscos frescos","Centro de Texmelucan"],
 "theme":{"bg":"#f2f8fb","ink":"#0f2a3a","c1":"#1b6f93","c2":"#8fd3e8","c3":"#ff7a59","accent":"#ff6a45","font":"'Nunito', system-ui, sans-serif","head":"'Baloo 2', 'Nunito', sans-serif"},
 "fonts":"Baloo+2:wght@600;800&family=Nunito:wght@400;700",
 "art":["shrimp","fish","wave","shrimp"],
 "recs":[("Aguachile verde","Camarón curtido en limón con chile serrano, pepino y cebolla morada.","shrimp"),("Pescado a la talla","Filete adobado a la parrilla, con arroz y ensalada.","fish"),("Coctel campechano","Camarón, pulpo y ostión en salsa de la casa.","wave")],
 "menu":{"Cocteles y crudos":[("Coctel de camarón","$150"),("Campechano","$175"),("Aguachile verde o negro","$185"),("Tostada de ceviche","$55")],
         "Platos fuertes":[("Pescado a la talla","$210"),("Camarones a la diabla","$195"),("Filete empapelado","$190"),("Mojarra frita","$170")],
         "Bebidas":[("Michelada","$70"),("Agua de horchata o jamaica","$35"),("Refresco","$30"),("Limonada","$40")]},
},
]

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
:root{--bg:%(bg)s;--ink:%(ink)s;--c1:%(c1)s;--c2:%(c2)s;--c3:%(c3)s;--accent:%(accent)s}
html{scroll-behavior:smooth}
body{background:var(--bg);color:var(--ink);font-family:%(font)s;line-height:1.6;font-size:17px}
h1,h2,h3{font-family:%(head)s;line-height:1.15}
a{color:inherit}
.demo{background:var(--ink);color:var(--bg);font-size:13px;text-align:center;padding:6px 12px;opacity:.85}
nav{position:sticky;top:0;z-index:10;display:flex;justify-content:space-between;align-items:center;padding:14px 6vw;background:color-mix(in srgb,var(--bg) 88%%,transparent);backdrop-filter:blur(10px);border-bottom:1px solid color-mix(in srgb,var(--ink) 10%%,transparent)}
nav .logo{font-family:%(head)s;font-weight:800;font-size:22px;text-decoration:none}
nav ul{display:flex;gap:24px;list-style:none}
nav ul a{text-decoration:none;font-weight:600;opacity:.8}
nav ul a:hover{opacity:1;color:var(--accent)}
.btn{display:inline-block;background:var(--accent);color:#fff;padding:13px 26px;border-radius:999px;font-weight:700;text-decoration:none;transition:transform .15s}
.btn:hover{transform:translateY(-2px)}
.btn.ghost{background:transparent;color:var(--ink);border:2px solid currentColor}
.hero{display:grid;grid-template-columns:1.1fr .9fr;gap:40px;align-items:center;padding:70px 6vw 60px;min-height:78vh}
.hero .kind{text-transform:uppercase;letter-spacing:.18em;font-size:13px;font-weight:700;color:var(--accent)}
.hero h1{font-size:clamp(44px,6.5vw,86px);margin:10px 0 18px}
.hero p{font-size:20px;max-width:520px;opacity:.85;margin-bottom:28px}
.hero .ctas{display:flex;gap:12px;flex-wrap:wrap}
.stars{margin-top:26px;font-weight:700;display:flex;align-items:center;gap:8px}
.stars span{color:#f6b73c;font-size:22px;letter-spacing:2px}
.hero-art{aspect-ratio:1;border-radius:46%% 54%% 40%% 60%%/55%% 40%% 60%% 45%%;background:var(--c2);display:grid;place-items:center;padding:12%%;animation:blob 12s ease-in-out infinite}
@keyframes blob{50%%{border-radius:58%% 42%% 55%% 45%%/42%% 58%% 42%% 58%%}}
.hero-art svg{width:100%%;height:100%%;animation:float 5s ease-in-out infinite}
@keyframes float{50%%{transform:translateY(-10px)}}
section{padding:80px 6vw}
.section-title{text-align:center;margin-bottom:46px}
.section-title small{display:block;text-transform:uppercase;letter-spacing:.2em;font-weight:700;color:var(--accent);font-size:13px;margin-bottom:8px}
.section-title h2{font-size:clamp(32px,4vw,48px)}
.badges{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin-top:26px}
.badges span{background:var(--c2);color:var(--ink);padding:7px 16px;border-radius:999px;font-weight:600;font-size:14px}
.about{max-width:760px;margin:auto;text-align:center;font-size:20px}
.alt{background:color-mix(in srgb,var(--c2) 35%%,var(--bg))}
.recs{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:26px;max-width:1100px;margin:auto}
.card{background:var(--bg);border-radius:24px;overflow:hidden;box-shadow:0 10px 30px color-mix(in srgb,var(--ink) 12%%,transparent);transition:transform .2s}
.card:hover{transform:translateY(-6px)}
.card .img{aspect-ratio:4/3;background:var(--c2);display:grid;place-items:center;padding:18%%}
.card .img svg{width:100%%;height:100%%}
.card div.t{padding:20px 22px 24px}
.card h3{font-size:22px;margin-bottom:6px}
.card p{opacity:.8;font-size:15px}
.tag{display:inline-block;font-size:12px;font-weight:700;color:var(--accent);text-transform:uppercase;letter-spacing:.1em;margin-bottom:6px}
.menu{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:40px;max-width:1100px;margin:auto}
.menu h3{font-size:26px;border-bottom:3px solid var(--accent);padding-bottom:8px;margin-bottom:16px}
.menu li{list-style:none;display:flex;align-items:baseline;gap:8px;padding:7px 0}
.menu li .dots{flex:1;border-bottom:2px dotted color-mix(in srgb,var(--ink) 30%%,transparent)}
.menu li b{color:var(--accent)}
.note{text-align:center;opacity:.6;font-size:14px;margin-top:30px}
.gallery{display:grid;grid-template-columns:2fr 1fr 1fr;grid-template-rows:220px 220px;gap:16px;max-width:1100px;margin:auto}
.gallery div{border-radius:22px;display:grid;place-items:center;padding:14%%}
.gallery div:first-child{grid-row:span 2}
.gallery div{background:var(--c2)}.gallery div:nth-child(even){background:color-mix(in srgb,var(--c2) 55%%,var(--bg))}
.gallery svg{width:100%%;height:100%%;max-height:100%%}
.visit{display:grid;grid-template-columns:1fr 1.2fr;gap:40px;max-width:1100px;margin:auto;align-items:stretch}
.info{background:var(--bg);border-radius:24px;padding:34px;box-shadow:0 10px 30px color-mix(in srgb,var(--ink) 12%%,transparent)}
.info h3{font-size:18px;color:var(--accent);margin:18px 0 4px;text-transform:uppercase;letter-spacing:.1em}
.info h3:first-child{margin-top:0}
.info .ctas{display:flex;gap:10px;flex-wrap:wrap;margin-top:26px}
iframe{width:100%%;height:100%%;min-height:380px;border:0;border-radius:24px}
footer{text-align:center;padding:40px 6vw;opacity:.7;font-size:14px}
.wa{position:fixed;right:22px;bottom:22px;width:62px;height:62px;border-radius:50%%;background:#25d366;display:grid;place-items:center;box-shadow:0 8px 24px rgba(0,0,0,.25);z-index:20}
.wa svg{width:34px;height:34px;fill:#fff}
.reveal{opacity:0;transform:translateY(24px);transition:all .7s ease}
.reveal.on{opacity:1;transform:none}
@media(max-width:820px){.hero,.visit{grid-template-columns:1fr}.hero{padding-top:40px;text-align:center}.hero p{margin-inline:auto}.hero .ctas,.stars{justify-content:center}.hero-art{max-width:320px;margin:auto}nav ul{display:none}.gallery{grid-template-columns:1fr 1fr;grid-template-rows:repeat(3,160px)}.gallery div:first-child{grid-row:auto;grid-column:span 2}}
"""

WA = '<svg viewBox="0 0 24 24"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.2c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7-2.8-1.1-4.5-3.9-4.7-4.1-.1-.2-1.1-1.5-1.1-2.9s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 2c.1.2.1.4 0 .5l-.3.5-.4.4c-.1.1-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.4 2.4 1.5.3.1.5.1.6-.1l.9-1.1c.2-.3.4-.2.7-.1l1.9.9c.3.1.5.2.5.3.1.2.1.7-.1 1.4z"/></svg>'

def build(p):
    e = html.escape
    t = p["theme"]
    digits = "".join(c for c in p["phone"] if c.isdigit())
    wa = f"https://wa.me/{digits}?text=" + urllib.parse.quote(f"Hola {p['name']}, vi su página web y quiero hacer un pedido / reservar.")
    maps = f"https://www.google.com/maps/search/?api=1&query={p['lat']},{p['lng']}"
    embed = f"https://maps.google.com/maps?q={p['lat']},{p['lng']}&z=17&output=embed"
    recs = "".join(f'<article class="card reveal"><div class="img">{ART[a]}</div><div class="t"><span class="tag">Recomendado</span><h3>{e(n)}</h3><p>{e(d)}</p></div></article>' for n,d,a in p["recs"])
    menu = "".join(f'<div class="reveal"><h3>{e(cat)}</h3><ul>' + "".join(f'<li>{e(n)}<span class="dots"></span><b>{e(pr)}</b></li>' for n,pr in items) + '</ul></div>' for cat,items in p["menu"].items())
    gal = "".join(f'<div class="reveal">{ART[a]}</div>' for a in (p["art"]+[p["recs"][0][2]]))
    hours = "".join(f"<div>{e(d)}: <b>{e(h)}</b></div>" for d,h in p["hours"])
    badges = "".join(f"<span>{e(b)}</span>" for b in p["badges"])
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(p['full'])} · {e(p['kind'])} en San Martín Texmelucan</title>
<meta name="description" content="{e(p['tagline'])}. {e(p['address'])}. Tel. {e(p['phone'])}.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family={p['fonts']}&display=swap" rel="stylesheet">
<style>{CSS % t}</style></head><body>
<div class="demo">Vista previa · Propuesta de sitio web para {e(p['full'])} · Menú, precios e imágenes de ejemplo</div>
<nav><a class="logo" href="#">{e(p['name'])}</a><ul><li><a href="#nosotros">Nosotros</a></li><li><a href="#recomendados">Recomendados</a></li><li><a href="#menu">Menú</a></li><li><a href="#visitanos">Visítanos</a></li></ul><a class="btn" href="{wa}" target="_blank" rel="noopener">Pedir por WhatsApp</a></nav>
<header class="hero"><div><div class="kind">{e(p['kind'])} · San Martín Texmelucan</div><h1>{e(p['name'])}</h1><p>{e(p['tagline'])}.</p>
<div class="ctas"><a class="btn" href="#menu">Ver menú</a><a class="btn ghost" href="{maps}" target="_blank" rel="noopener">Cómo llegar</a></div>
<div class="stars"><span>★★★★★</span>{e(p['rating'])} en Google Maps</div></div>
<div class="hero-art">{ART[p['art'][0]]}</div></header>
<section id="nosotros" class="alt"><div class="section-title"><small>Nosotros</small><h2>Bienvenidos a {e(p['name'])}</h2></div><p class="about reveal">{e(p['about'])}</p><div class="badges">{badges}</div></section>
<section id="recomendados"><div class="section-title"><small>Lo más pedido</small><h2>Nuestros recomendados</h2></div><div class="recs">{recs}</div></section>
<section id="menu" class="alt"><div class="section-title"><small>Carta</small><h2>Menú</h2></div><div class="menu">{menu}</div><p class="note">Precios en pesos mexicanos. Sujetos a cambio.</p></section>
<section id="galeria"><div class="section-title"><small>Galería</small><h2>Así se vive {e(p['name'])}</h2></div><div class="gallery">{gal}</div></section>
<section id="visitanos" class="alt"><div class="section-title"><small>Visítanos</small><h2>Te esperamos</h2></div>
<div class="visit"><div class="info reveal"><h3>Dirección</h3><p>{e(p['address'])}</p><h3>Horario</h3>{hours}<h3>Teléfono</h3><p><a href="tel:{digits}">{e(p['phone'])}</a></p>
<div class="ctas"><a class="btn" href="tel:{digits}">Llamar</a><a class="btn ghost" href="{maps}" target="_blank" rel="noopener">Abrir en Google Maps</a></div></div>
<iframe loading="lazy" src="{embed}" title="Mapa de {e(p['full'])}"></iframe></div></section>
<footer>© 2026 {e(p['full'])} · San Martín Texmelucan, Puebla</footer>
<a class="wa" href="{wa}" target="_blank" rel="noopener" aria-label="WhatsApp">{WA}</a>
<script>const io=new IntersectionObserver(es=>es.forEach(x=>x.isIntersecting&&x.target.classList.add('on')),{{threshold:.15}});document.querySelectorAll('.reveal').forEach(el=>io.observe(el));</script>
</body></html>"""

for p in PLACES:
    open(f"{OUT}/{p['slug']}.html","w").write(build(p))
idx = "".join(f'<a href="{p["slug"]}.html"><b>{p["full"]}</b><span>{p["kind"]} · ★ {p["rating"]} · {p["phone"]}</span></a>' for p in PLACES)
open(f"{OUT}/index.html","w").write(f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Propuestas de sitio web · Texmelucan</title>
<style>body{{font-family:system-ui;background:#f5f3ef;padding:50px 6vw;color:#222}}h1{{margin-bottom:24px}}a{{display:block;background:#fff;padding:20px 24px;border-radius:16px;margin-bottom:14px;text-decoration:none;color:inherit;box-shadow:0 4px 14px rgba(0,0,0,.06)}}a span{{display:block;opacity:.65;margin-top:4px}}</style></head><body><h1>Propuestas de sitio web · San Martín Texmelucan</h1>{idx}</body></html>""")
print("ok")
