"""render.py BOARD LAYER OUT.png [report.json] [x0 y0 x1 y1 scale] — pours, tracks, pads(outline), vias; new vias orange."""
import re,sys,json
from PIL import Image,ImageDraw
sys.path.insert(0,__import__('os').path.dirname(__file__))
import boardlib as L
s=open(sys.argv[1]).read(); layer=sys.argv[2]; out=sys.argv[3]
new=set()
if len(sys.argv)>4 and sys.argv[4]!='-':
    new={(v['x'],v['y']) for v in json.load(open(sys.argv[4]))['vias']}
X0,Y0,X1,Y1,SC=(98,98,182,162,16) if len(sys.argv)<=5 else tuple(float(a) for a in sys.argv[5:10])
b=L.parse(s)
im=Image.new('RGB',(int((X1-X0)*SC),int((Y1-Y0)*SC)),'white'); dr=ImageDraw.Draw(im)
T=lambda x,y:((x-X0)*SC,(y-Y0)*SC)
for z in b['zones']:
    if z['keepout']:
        continue
    for lay,pts in z['fills']:
        if lay!=layer: continue
        col=(150,210,150) if z['net']=='GND' else (150,170,230) if 'PRI' in z['net'] else (240,200,140)
        dr.polygon([T(*p) for p in pts],fill=col)
for z in b['zones']:
    if z['keepout'] and (layer in z['layers']):
        dr.polygon([T(*p) for p in z['outline']],outline=(200,0,200))
for a,e,w,lay,n in b['segs']:
    if lay==layer: dr.line([T(*a),T(*e)],fill=(200,40,40),width=max(1,int(w*SC)))
side='F' if layer=='F.Cu' else 'B'
for fp in b['fps']:
    for p in fp['pads']:
        if p['type']!='smd' or p['layers'][0].startswith(side) or p['layers'][0]=='*.Cu':
            if p['type']=='smd' and not p['layers'][0].startswith(side): continue
            dr.polygon([T(*q) for q in L.rect_poly(p['x'],p['y'],p['w']/2,p['h']/2,p['rot'])],outline=(90,90,90))
for x,y,n,sz in b['vias']:
    cx,cy=T(x,y); r=sz/2*SC
    col=(255,140,0) if (x,y) in new else ((0,0,0) if n in('GND','GND_PRI') else (40,80,220))
    dr.ellipse([cx-r,cy-r,cx+r,cy+r],fill=col)
for x in range(int(X0)+(10-int(X0)%10)%10,int(X1)+1,10 if X1-X0>30 else 2): dr.text(T(x,Y0+0.3),str(x),fill=(0,0,0))
for y in range(int(Y0)+(10-int(Y0)%10)%10,int(Y1)+1,10 if Y1-Y0>30 else 2): dr.text(T(X0+0.1,y),str(y),fill=(0,0,0))
im.save(out)
