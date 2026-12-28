import json
V=lambda o,at,size=0.4,**k:{"object":o,"at":at,"size":size,**k}
BOT=lambda at,size=0.8,**k:V("khamrah",at,size,**k)
PED=lambda x=0,z=3.0,s=1.0:{"m":"pedestal","at":[x,0,z],"scale":s}
def M(m,*ps): return [{"m":m,"at":[x,0,z],"scale":s,"yaw":(x*37)%90,"glow":True} for x,z,s in ps]
S=[]
def sc(n,story,say=None): S.append({"story":{"extras":False,"cars":False,"dress":False,**story},"narration":n,**({"say":say} if say else {})})
OASIS=lambda:M("datepalm",(-1.75,4.6,1.05),(1.9,5.2,1.15),(-3.6,7.2,1.2),(4.2,8,1.2),(0.4,9.6,1.15))+[{"m":"pond","at":[0,0,6.4],"scale":1.3},{"m":"rock","at":[-3.2,0,5.6],"scale":0.5},{"m":"rock","at":[3.4,0,6.6],"scale":0.6}]
sc("Si quieres oler a postre de canela con dátiles, este perfume es para ti.",
 {"set":"desert","props":OASIS()+[PED(0,3,1.1)],"actors":[BOT([0,0.88,2.95],0.82),V("dates",[-1.05,0,3.2],0.36),V("cinnamon",[1.1,0,3.4],0.32)],"shot":"push","look":[0,1.25,3],"dist":3.3,
  "fx":[{"type":"mist","at":[0.08,0.28],"pos":[0.1,1.95,2.8],"dir":1,"size":0.9,"color":"#ffe9c4"}],"icons":["🌴","🍮","✨"],"icons_at":0.25,"icons_y":0.1})
sc("Es Khamrah, de Lattafa. El frasco parece de cristal tallado, y viene en una caja negra con dorado.",
 {"set":"minimal","wall":"#f0d3a4","props":[PED(0,3,1.55)],"actors":[BOT([-0.44,1.24,2.65],0.62),V("khamrahbox",[0.42,1.24,3.3],0.82,appear=0.6)],"shot":"push","look":[0,1.75,3],"dist":3.2,"label":"Khamrah"},
 "Es Jamra, de Latafa. El frasco parece de cristal tallado, y viene en una caja negra con dorado.")
sc("Abre con canela y nuez moscada, calientitas y especiadas.",
 {"set":"forest","props":M("tree",(-2.3,6,1.1),(2.5,6.6,1.2))+M("bush",(-1.7,5,1),(1.9,5.4,1)),"actors":[V("cinnamon",[-0.35,0.55,2.9],0.62,appear=0.12,float=True),V("nutmeg",[0.62,0.15,2.7],0.55,appear=0.42,float=True)],"shot":"push","look":[0,1.05,3],"dist":3.5,"label":"1 · Salida"})
sc("Y con bergamota, un cítrico que le da frescura.",
 {"set":"field","props":M("lemontree",(-1.7,5,1),(1.8,5.3,1.05),(-3.3,7.4,1.1),(3.5,7.8,1.1),(0.1,8.8,1.1)),"actors":[V("bergamot",[0,0.35,2.9],0.85,appear=0.1,float=True)],"shot":"orbit","look":[0,1.15,3],"dist":3.7,"label":"1 · Salida"})
sc("Luego llega el protagonista: el dátil, dulce y meloso.",
 {"set":"desert","props":OASIS(),"actors":[V("dates",[0,0.4,2.9],0.95,appear=0.3,float=True)],"shot":"orbit","look":[0,1.25,3],"dist":3.8,"label":"2 · Corazón"})
sc("Lo acompaña el praliné, que es como un caramelo de nueces.",
 {"set":"minimal","wall":"#f6c9a0","props":[PED(0,3,1.1)],"actors":[V("praline",[0,0.9,3],0.66,appear=0.12)],"shot":"push","look":[0,1.25,3],"dist":3.2,"label":"2 · Corazón"})
sc("Y el nardo, una flor blanca muy perfumada.",
 {"set":"field","props":M("tuberose",(-0.95,3.6,0.8),(1.0,3.7,0.8),(-0.5,4.6,0.8),(0.6,4.8,0.8),(-1.8,4.5,0.8),(1.9,4.7,0.8),(-1.2,6,0.9),(1.3,6.2,0.9),(0.1,6.6,0.9),(-2.7,6.4,0.9),(2.8,6.6,0.9))+M("tree",(-4,10,1.2),(4.3,11,1.3)),
  "actors":[V("tuberose",[0,0,2.8],0.95,glow=True)],"shot":"push","look":[0,1.2,3],"dist":3.5,"label":"2 · Corazón"})
sc("Al final se queda lo cremoso: vainilla y haba tonka.",
 {"set":"minimal","wall":"#f7e3b8","props":[PED(0,3,1.3)],"actors":[V("vanilla",[-0.32,1.06,3],0.8,appear=0.35),V("tonka",[0.42,1.06,2.8],0.5,appear=0.65)],"shot":"push","look":[0,1.45,3],"dist":3.3,"label":"3 · Fondo"})
sc("Con madera, y con mirra y benjuí, que son resinas de árbol.",
 {"set":"forest","props":M("tree",(-2.4,6.2,1.15),(2.3,6,1.1))+M("bush",(-1.9,5.2,1),(1.7,5,1)),"actors":[V("logs",[-0.55,0,3.1],0.7,appear=0.08),V("resin",[0.6,0.15,2.8],0.62,appear=0.35,float=True)],"shot":"orbit","look":[0,1.0,3],"dist":3.6,"label":"3 · Fondo"})
sc("Salió en dos mil veintidós, y es para mujer y para hombre.",
 {"set":"minimal","wall":"#e6b877","props":[PED(0,3,1.2)],"actors":[BOT([0,0.96,3],0.85)],"shot":"orbit","look":[0,1.5,3],"dist":2.8,"big":{"text":"2022","sub":"eau de parfum · para mujer y hombre","at":0.1,"y":0.08,"scale":0.8}})
sc("Dulce, especiado y cálido, todo en uno. ¿Te gustaría oler así? Sígueme para conocer más perfumes.",
 {"set":"desert","props":OASIS()+[PED(0,3,1.25)],"actors":[{"image":"product.png","at":[0,1.0,2.95],"size":1.5}],"shot":"push","look":[0,1.6,3],"dist":3.4,"icons":["🌴","🍮","🌰"],"icons_at":0.03,"icons_step":0.6,"icons_y":0.12})
json.dump({"format":"short","look":"story","voice":"auto","style":{"fg":"#FFFFFF","accent":"#FFB000"},"scenes":S},open("storyboard.json","w"),ensure_ascii=False,indent=1)
