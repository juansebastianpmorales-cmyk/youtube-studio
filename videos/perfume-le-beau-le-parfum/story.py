import json
V=lambda o,at,size=0.4,**k:{"object":o,"at":at,"size":size,**k}
BOT=lambda at,size=0.8,**k:V("torsobottle",at,size,**k)
PED=lambda x=0,z=3.0,s=1.0:{"m":"pedestal","at":[x,0,z],"scale":s}
def M(m,*ps): return [{"m":m,"at":[x,0,z],"scale":s,"yaw":(x*37)%90,"glow":True} for x,z,s in ps]
S=[]
def sc(n,story,say=None): S.append({"story":{"extras":False,"cars":False,"dress":False,**story},"narration":n,**({"say":say} if say else {})})
BEACH=lambda:M("cocopalm",(-1.75,4.6,1.05),(1.9,5.2,1.15),(-3.6,7.2,1.2),(4.2,8,1.2),(0.3,8.6,1.1))+[{"m":"rock","at":[-3.4,0,5.4],"scale":0.5},{"m":"rock","at":[3.3,0,6.2],"scale":0.6}]
sc("Si quieres oler a coco en una isla prohibida, este perfume es para ti.",
 {"set":"beach","props":BEACH()+[PED(0,3,0.95)],"actors":[BOT([0,0.76,2.95],0.95),V("coconuts",[-1.0,0,3.3],0.32),V("coconuts",[1.05,0,3.5],0.3)],"shot":"push","look":[0,1.3,3],"dist":3.3,
  "fx":[{"type":"mist","at":[0.08,0.28],"pos":[0.1,2.35,2.8],"dir":1,"size":0.9,"color":"#d8fff4"}],"icons":["🥥","🌴","🌊"],"icons_at":0.25,"icons_y":0.1})
sc("Es Le Beau Le Parfum, de Jean Paul Gaultier. El frasco es un torso con una hoja dorada, y viene en su propia lata.",
 {"set":"minimal","wall":"#bfe9da","props":[PED(0,3,1.35)],"actors":[BOT([-0.4,1.08,2.85],0.85),V("greentin",[0.42,1.08,3.1],0.78,appear=0.68)],"shot":"push","look":[0,1.65,3],"dist":3.1,"label":"Le Beau Le Parfum"},
 "Es Le Bo Le Parfám, de Yan Pol Gotié. El frasco es un torso con una hoja dorada, y viene en su propia lata.")
sc("Arranca fresco y jugoso, con piña.",
 {"set":"field","props":M("pinaplant",(-1.5,4.2,1),(1.5,4.4,1),(-2.8,5.6,1.1),(0.1,5.8,1.1),(2.9,5.9,1.1),(-1.5,7.4,1.1),(1.6,7.6,1.1),(-3.8,8.6,1.2),(4,8.8,1.2),(0.2,9.6,1.2))+M("cocopalm",(-4.4,11,1.2),(4.6,12,1.3)),
  "actors":[V("pina",[0,0.3,2.9],0.85,appear=0.15,float=True)],"shot":"orbit","look":[0,1.15,3],"dist":3.9,"label":"1 · Salida"})
sc("El jengibre le da un toque picosito.",
 {"set":"minimal","wall":"#ffd9a0","props":[PED()],"actors":[V("ginger",[0,0.84,3],0.75,appear=0.08)],"shot":"push","look":[0,1.25,3],"dist":3.5,"label":"1 · Salida"})
sc("Y en alguna tienda también mencionan iris y ciprés.",
 {"set":"field","props":M("cypress",(-1.6,5,0.9),(1.7,5.2,0.95),(-3.0,7,1),(3.2,7.2,1),(-1.6,9.5,1),(1.7,9.8,1))+M("irisflower",(-0.95,3.5,0.75),(1.0,3.6,0.75),(-0.5,4.2,0.75),(0.55,4.3,0.75),(-1.6,3.9,0.7),(1.7,4,0.7)),
  "actors":[V("irisflower",[0,0,2.8],0.95)],"shot":"push","look":[0,1.2,3],"dist":3.8,"label":"1 · Salida"})
sc("Luego llega el protagonista: el coco, cremoso y con un toque de madera.",
 {"set":"beach","props":BEACH(),"actors":[V("coconuts",[0,0.5,2.9],0.8,appear=0.3,float=True),V("coconuts",[-1.05,0,3.5],0.28),V("coconuts",[1.1,0,3.7],0.28)],"shot":"orbit","look":[0,1.3,3],"dist":3.9,"label":"2 · Corazón"})
sc("Y al final se queda lo cálido: haba tonka y sándalo.",
 {"set":"forest","props":M("tree",(-2.3,6,1.1),(2.5,6.6,1.2))+M("bush",(-1.6,5,1),(1.8,5.4,1)),"actors":[V("tonka",[-0.6,0.25,2.8],0.6,appear=0.45,float=True),V("logs",[0.55,0,3.1],0.7,appear=0.7,glow=True)],"shot":"push","look":[0,1.0,3],"dist":3.7,"label":"3 · Fondo"})
sc("Con un fondo de ámbar.",
 {"set":"minimal","wall":"#f6c07e","props":[PED()],"actors":[V("amber",[0,0.82,3],0.75,appear=0.05)],"shot":"orbit","look":[0,1.25,3],"dist":3.5,"label":"3 · Fondo"})
sc("Salió en dos mil veintidós, y lo creó el perfumista Quentin Bisch.",
 {"set":"minimal","wall":"#a9dfe0","props":[PED()],"actors":[BOT([0,0.8,3],1.0)],"shot":"orbit","look":[0,1.5,3],"dist":2.75,"big":{"text":"2022","sub":"eau de parfum intense · para hombre","at":0.1,"y":0.08,"scale":0.8}},
 "Salió en dos mil veintidós, y lo creó el perfumista Kentán Bish.")
sc("Fresco, cremoso y cálido, todo en uno. ¿Te gustaría oler así? Sígueme para conocer más perfumes.",
 {"set":"beach","props":BEACH()+[PED(0,3,1.2)],"actors":[{"image":"product.png","at":[0,0.96,2.95],"size":1.8}],"shot":"push","look":[0,1.7,3],"dist":3.3,"icons":["🍍","🥥","🌳"],"icons_at":0.03,"icons_step":0.6,"icons_y":0.12})
json.dump({"format":"short","look":"story","voice":"auto","style":{"fg":"#FFFFFF","accent":"#FFB000"},"scenes":S},open("storyboard.json","w"),ensure_ascii=False,indent=1)
