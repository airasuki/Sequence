from PIL import Image,ImageDraw
import random,math
random.seed(42)
im=Image.new('RGB',(2200,640));d=ImageDraw.Draw(im)
for y in range(640):
 t=min(1,y/425)
 d.line((0,y,2200,y),fill=tuple(int(a+(b-a)*t) for a,b in zip((31,78,108),(245,172,122))))
d.ellipse((1400,198,1550,348),'#ffe1ac')
for j,c in enumerate(['#968e87','#727f82','#476877','#2c5265','#153747']):
 pts=[];r=0
 for x in range(0,2205,4):
  r=.94*r+random.uniform(-4,4)
  y=280+36*j+math.sin(x/156+j)*38+math.sin(x/73+j)*15+r-abs(x-1480)*.082
  pts.append((x,y))
 d.polygon(pts+[(2200,500),(0,500)],fill=c)
for y in range(431,640):
 k=(y-431)/209
 d.line((0,y,2200,y),fill=(int(90-63*k),int(128-58*k),int(139-50*k)))
 for _ in range(26):
  x=random.randrange(2200)
  d.line((x,y,x+random.randrange(3,40),y),fill='#e1b58e' if abs(x-1470)<random.randrange(160) else '#426777')
for i in range(12):
 x=random.randrange(1030,1390);y=random.randrange(145,245);w=random.randrange(5,16)
 d.line([(x-w,y-4),(x,y),(x+w,y-5)],'#243b44',2)
im.save('coast.png')
im=Image.new('RGBA',(256,256));d=ImageDraw.Draw(im);d.rounded_rectangle((0,0,255,255),60,'#122830')
for i,h in enumerate([73,138,101,57]):
 x=53+42*i;d.rounded_rectangle((x,128-h//2,x+25,128+h//2),13,'#a4edcf')
im.save('icon.ico',sizes=[(i,i) for i in (16,24,32,48,64,128,256)])
