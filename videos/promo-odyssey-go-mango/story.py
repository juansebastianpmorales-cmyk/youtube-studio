import json
V=lambda o,at,size=0.4,**k:{"object":o,"at":at,"size":size,**k}
BOT=lambda at,size=0.8,**k:V("mangoperfume",at,size,**k)
PED=lambda x=0,z=3.0,s=1.0:{"m":"pedestal","at":[x,0,z],"scale":s}
S=[]
def sc(n,story,say=None): S.append({"story":{"extras":False,"cars":False,"dress":False,**story},"narration":n,**({"say":say} if say else {})})
def beach(near=True):      # a beach with mango palms and nobody on it
    P=[{"m":"mangopalm","at":[-1.75,0,4.6],"yaw":8,"scale":1.05},{"m":"mangopalm","at":[1.9,0,5.2],"yaw":30,"scale":1.15},{"m":"mangopalm","at":[-3.6,0,7.2],"yaw":50,"scale":1.2},
       {"m":"mangopalm","at":[4.2,0,8],"yaw":70,"scale":1.2},{"m":"mangopalm","at":[0.3,0,8.6],"yaw":20,"scale":1.1},{"m":"rock","at":[-3.4,0,5.4],"scale":0.5},{"m":"rock","at":[3.3,0,6.2],"scale":0.6}]
    return P
SAND=[V("mango",[-1.05,0,3.5],0.26),V("mango",[1.15,0,3.8],0.24),V("mango",[0.95,0,2.6],0.22)]
sc("Si quieres oler a mango tropical, este perfume es para ti.",
 {"set":"beach","props":beach()+[{"m":"crate","at":[0,0,3.05],"scale":0.8}],"actors":SAND+[BOT([0,0.8,2.95],0.85)],"shot":"push","look":[0,1.35,3],"dist":3.9,
  "fx":[{"type":"mist","at":[0.1,0.3],"pos":[0.15,1.95,2.8],"dir":1,"size":0.9}],"icons":["🥭","🌴","🌊"],"icons_at":0.25})
sc("Parece un termo, pero no se bebe. Es Odyssey Go Mango, de Armaf.",
 {"set":"minimal","wall":"#ffd873","props":[PED(0,3.0,1.35)],"actors":[BOT([-0.36,1.08,2.85],0.72),V("mangobox",[0.36,1.08,3.15],0.7)],"shot":"push","look":[0,1.6,3],"dist":3.4,
  "fx":[{"type":"mist","at":[0.42,0.6],"pos":[-0.2,2.1,2.7],"dir":1,"size":0.9}],"label":"Odyssey Go Mango"},
 "Parece un termo, pero no se bebe. Es Ódisi Gou Mango, de Ármaf.")
sc("Y su aroma va cambiando. Primero sale lo fresco: el limón.",
 {"set":"field","props":[{"m":"lemontree","at":[x,0,z],"scale":s} for x,z,s in ((-1.7,4.8,1.05),(1.8,5.2,1.1),(0.1,7.4,1.15),(-3.7,7.6,1.2),(3.9,8.2,1.2),(-1.9,10.5,1.2),(2,11,1.2))]+[{"m":"bush","at":[-6,0,12]},{"m":"bush","at":[6,0,13]}],
  "actors":[V("lemonfruit",[0,0.5,2.9],0.75,appear=0.3,float=True),V("lemonfruit",[-1.1,0,3.4],0.3),V("lemonfruit",[1.15,0,3.6],0.3),V("lemonfruit",[0.75,0,2.7],0.26)],"shot":"orbit","look":[0,1.25,3],"dist":3.9,"label":"1 · Al principio"})
sc("Con el toque picosito del jengibre y la pimienta rosa.",
 {"set":"minimal","wall":"#f7c9cf","props":[PED(-0.62,3,0.8),PED(0.62,3,0.8)],"actors":[V("ginger",[-0.62,0.66,3],0.52,appear=0.2),V("pinkpepper",[0.62,0.66,3],0.62,appear=0.55)],"shot":"push","look":[0,1.15,3],"dist":3.6,"label":"1 · Al principio"})
sc("Luego llega el protagonista: el mango maduro, dulce y bien tropical.",
 {"set":"beach","props":beach(),"actors":SAND+[V("mango",[0,0.45,2.9],0.85,appear=0.3,float=True)],"shot":"orbit","look":[0,1.35,3],"dist":3.9,"label":"2 · En el corazón"})
sc("Lo acompañan el haba tonka y las maderas secas.",
 {"set":"forest","props":[{"m":"tree","at":[-2.3,0,6],"scale":1.1,"glow":True},{"m":"tree","at":[2.5,0,6.6],"scale":1.2,"glow":True},{"m":"bush","at":[-1.6,0,5],"glow":True},{"m":"bush","at":[1.8,0,5.4],"glow":True}],
  "actors":[V("tonka",[-0.6,0.25,2.8],0.6,appear=0.2,float=True),V("logs",[0.55,0,3.1],0.7,appear=0.55,glow=True)],"shot":"push","look":[0,1.0,3],"dist":3.7,"label":"2 · En el corazón"})
sc("Y al final se queda lo cálido: la vainilla.",
 {"set":"minimal","wall":"#f4e3c6","props":[PED()],"actors":[V("vanilla",[0,0.82,3],0.85,appear=0.35)],"shot":"orbit","look":[0,1.35,3],"dist":3.4,"label":"3 · Al final"})
sc("Con ámbar, almizcle y un toque de nuez.",
 {"set":"minimal","wall":"#f3b878","props":[PED(-0.62,3,0.8),PED(0.62,3,0.8)],"actors":[V("amber",[-0.62,0.66,3],0.6,appear=0.05),V("hazelnut",[0.62,0.66,3],0.62,appear=0.4)],"shot":"push","look":[0,1.15,3],"dist":3.6,"label":"3 · Al final"})
sc("Trae cien mililitros, y varias tiendas lo venden como unisex.",
 {"set":"minimal","wall":"#cfe08a","props":[PED()],"actors":[BOT([0,0.8,3],0.95)],"shot":"push","look":[0,1.45,3],"dist":3.6,"big":{"text":"100 ml","sub":"eau de parfum · unisex","at":0.12,"y":0.09,"scale":0.8}})
sc("Fresco, tropical y dulce, todo en uno. ¿A ti también te gustaría oler a mango? Te leo en los comentarios.",
 {"set":"beach","props":beach()+[{"m":"table","at":[0,-0.17,3.1]}],"actors":[{"image":"product.png","at":[0,0.68,2.9],"size":1.45}],"shot":"push","look":[0,1.35,3],"dist":3.1,"icons":["🍋","🥭","🍨"],"icons_at":0.03,"icons_step":0.6,"icons_y":0.13})
json.dump({"format":"short","look":"story","voice":"auto","style":{"fg":"#FFFFFF","accent":"#FFB000"},"scenes":S},open("storyboard.json","w"),ensure_ascii=False,indent=1)
