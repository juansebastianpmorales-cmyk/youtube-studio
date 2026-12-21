import json
P={"m":"mangoperfume"}
V=lambda o,at,size=0.4,**k:{"object":o,"at":at,"size":size,**k}
BOT=lambda at,size=0.62,**k:{"object":"mangoperfume","at":at,"size":size,**k}
S=[]
def sc(n,story,say=None): S.append({"story":story,"narration":n,**({"say":say} if say else {})})
sc("Este termo de mango no se bebe.",
 {"set":"beach","actors":[{"who":"man","at":[-0.75,0,3],"poses":[[0,"cheer"],[0.55,"shock"]],"shirt":"#2f9e8f"},BOT([0.45,0.85,2.9],0.75)],
  "props":[{"m":"crate","at":[0.45,0,3.0],"scale":0.85}],"shot":"push","look":[0,1.2,3],"dist":3.4,"fx":[{"type":"shake","at":0.6,"amount":7}]})
sc("Y si le das un trago, te vas a arrepentir. Porque adentro no hay jugo…",
 {"set":"beach","actors":[{"who":"man","at":[-0.8,0,3],"poses":[[0,"think"],[0.6,"shrug"]],"shirt":"#2f9e8f"},{"who":"girl","at":[1.35,0,3.4],"pose":"shock","face":"left"},BOT([0.3,0.85,2.9],0.75)],
  "props":[{"m":"crate","at":[0.3,0,3.0],"scale":0.85}],"shot":"orbit","look":[0.1,1.2,3],"dist":3.3,"icons":["🥤","🚫"],"icons_at":0.45})
sc("¡Hay perfume! Se llama Odyssey Go Mango, y es de la marca Armaf.",
 {"set":"room","actors":[BOT([-0.42,0.85,2.8],0.85),V("mangobox",[0.62,0.85,3.3],0.85,yaw=0)],
  "props":[{"m":"table","at":[0.1,0,3.0]}],"shot":"push","look":[0.1,1.45,3],"dist":3.05,"fx":[{"type":"mist","at":[0.02,0.2],"pos":[-0.1,2.05,2.7],"dir":1,"size":0.9}],
  "label":"Odyssey Go Mango"},
 "¡Hay perfume! Se llama Ódisi Gou Mango, y es de la marca Ármaf.")
sc("Y lo curioso es que huele a tres cosas distintas, según pasa el rato.",
 {"set":"street","cars":False,"actors":[{"who":"woman","at":[-0.6,0,3],"pose":"wave","shirt":"#f2a516"},BOT([0.55,0.85,2.9],0.7)],
  "props":[{"m":"crate","at":[0.55,0,3.0],"scale":0.85}],"shot":"orbit","look":[0,1.2,3],"dist":3.4,"icons":["1️⃣","2️⃣","3️⃣"],"icons_at":0.3,
  "fx":[{"type":"mist","at":[0.35],"pos":[0.4,1.85,2.8],"dir":-1,"size":0.7}]})
sc("Primero sale lo fresco: limón, jengibre y pimienta rosa.",
 {"set":"field","actors":[BOT([0,0.85,3.1],0.7),{"emoji":"🍋","at":[-0.9,1.2,2.8],"size":0.32,"glow":True,"appear":0.3,"float":True},V("ginger",[-0.85,0.45,2.7],0.34,float=True,appear=0.45),V("pinkpepper",[0.95,1.15,2.8],0.42,appear=0.65,float=True)],
  "props":[{"m":"crate","at":[0,0,3.2],"scale":0.85}],"shot":"low","look":[0,1.2,3],"dist":3.6,"label":"1 · Al principio"})
sc("Pero espera, que falta el protagonista. Unos minutos después, aparece el mango maduro, con haba tonka y maderas.",
 {"set":"field","actors":[{"who":"farmer","at":[-1.0,0,3],"poses":[[0,"think"],[0.45,"cheer"]]},V("mango",[0.2,0.0,2.4],0.75,appear=0.5),V("tonka",[1.0,0,2.3],0.42,appear=0.75),V("logs",[1.2,0,3.4],0.45,appear=0.86)],
  "props":[{"m":"mangotree","at":[0.5,0,4.6],"scale":1.15},{"m":"mangotree","at":[-2.6,0,6.5],"scale":1.2},{"m":"mangotree","at":[3.4,0,7],"scale":1.2}],
  "shot":"push","look":[0.1,1.15,3],"dist":4.3,"height":1.7,"label":"2 · En el corazón"})
sc("Y al final se queda lo cálido: vainilla, ámbar, almizcle y un toque de nuez.",
 {"set":"station","actors":[BOT([0,0.85,3.1],0.7),V("vanilla",[-0.95,1.05,2.8],0.5,appear=0.35,float=True),V("amber",[0.95,1.1,2.8],0.42,appear=0.5,float=True),V("hazelnut",[0.9,0.4,2.7],0.36,float=True,appear=0.8)],
  "props":[{"m":"crate","at":[0,0,3.2],"scale":0.85}],"shot":"orbit","look":[0,1.2,3],"dist":3.6,"label":"3 · Al final"})
sc("Trae cien mililitros, es eau de parfum, y varias tiendas lo venden como unisex.",
 {"set":"street","cars":False,"actors":[{"who":"man","at":[-1.0,0,3.1],"pose":"cheer","shirt":"#2f9e8f"},{"who":"woman","at":[1.0,0,3.1],"pose":"cheer","face":"left","shirt":"#f2a516"},BOT([0,0.85,2.9],0.75)],
  "props":[{"m":"crate","at":[0,0,3.0],"scale":0.85}],"shot":"push","look":[0,1.35,3],"dist":3.9,"big":{"text":"100 ml","sub":"eau de parfum · unisex","at":0.12,"y":0.11,"scale":0.8}},
 "Trae cien mililitros, es o de parfán, y varias tiendas lo venden como unisex.")
sc("O sea: empieza como limonada, sigue como mango maduro, y termina como postre de vainilla. ¿Tú te lo pondrías… o le darías el trago?",
 {"set":"beach","extras":False,"actors":[{"image":"product.png","at":[0,0.68,2.9],"size":1.45}],
  "props":[{"m":"table","at":[0,-0.17,3.1]}],"shot":"push","look":[0,1.3,3],"dist":2.9,"icons":["🍋","🥭","🍨"],"icons_at":0.13,"icons_step":1.7,"icons_y":0.15,
  "fx":[{"type":"burst","at":0.02,"pos":[0,1.2,4.2],"size":1.2}]})
json.dump({"format":"short","look":"story","voice":"auto","style":{"fg":"#FFFFFF","accent":"#FFB000"},"scenes":S},open("storyboard.json","w"),ensure_ascii=False,indent=1)
