"""Profile picture "Lo Vi y Lo Quise": a shopping bag in love, cel style. 1080x1080, safe inside a circle."""
from PIL import Image, ImageDraw
import math
N=2160; INK=(28,26,46); W=46
im=Image.new("RGB",(N,N),(255,200,30)); d=ImageDraw.Draw(im); c=N/2
for k in range(16):
    a=k*math.pi/8; b=a+math.pi/16
    d.polygon([(c,c+80)]+[(c+3000*math.cos(q),c+80+3000*math.sin(q)) for q in (a,b)],fill=(255,216,84))
def poly(p,f,w=W): d.polygon(p,fill=f); d.line(p+p[:2],fill=INK,width=w,joint="curve")
def heart(x,y,s,f,w):
    p=[(x+s*16*math.sin(t)**3/17,y-s*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/17) for t in (i*math.pi/60 for i in range(120))]
    poly(p,f,w)
# handles
d.arc([c-300,330,c+300,1010],180,360,fill=INK,width=150); d.arc([c-300+42,372,c+300-42,968],180,360,fill=(255,250,240),width=66)
# bag
poly([(c-520,690),(c+520,690),(c+600,1690),(c-600,1690)],(255,92,92))
d.polygon([(c+330,713),(c+498,713),(c+574,1667),(c+380,1667)],fill=(228,64,74))
d.polygon([(c-497,713),(c+497,713),(c+507,800),(c-507,800)],fill=(255,134,124))
for x in (-300,300): d.ellipse([c+x-36,722,c+x+36,794],fill=INK)
# face
for x in (-235,235):
    heart(c+x,1085,190,(255,255,255),34); d.ellipse([c+x-98,1000,c+x-38,1060],fill=(255,214,226))
    d.ellipse([c+x*1.75-75,1270,c+x*1.75+75,1350],fill=(255,150,150))
d.pieslice([c-190,1210,c+190,1570],0,180,fill=(110,20,40),outline=INK,width=36)
d.chord([c-105,1430,c+105,1640],200,340,fill=(255,140,150))
d.line([(c-200,1390),(c+200,1390)],fill=INK,width=36)
# sparkles
for x,y,s in ((400,560,130),(1760,520,105),(1800,1500,0),(330,1240,80)):
    if s: poly([(x+(s if i%2==0 else s*.36)*math.cos(i*math.pi/4),y+(s if i%2==0 else s*.36)*math.sin(i*math.pi/4)) for i in range(8)],(255,255,255),26)
im=im.resize((1080,1080),Image.LANCZOS); im.save("foto-perfil.png")
p=Image.new("RGB",(1000,640),(255,255,255))
for s,x in ((560,40),(200,660),(80,890)):
    m=Image.new("L",(s*4,s*4)); ImageDraw.Draw(m).ellipse([0,0,s*4-1,s*4-1],fill=255); p.paste(im.resize((s,s),Image.LANCZOS),(x,320-s//2),m.resize((s,s),Image.LANCZOS))
p.save("/tmp/claude-0/s/571686405304/scratchpad/circ.png")
