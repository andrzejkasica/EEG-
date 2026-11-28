import cairosvg,re,sys
from PIL import Image
# crop.py svg out.png x0 y0 x1 y1 pxpermm
svg,out=sys.argv[1],sys.argv[2]; x0,y0,x1,y1,sc=map(float,sys.argv[3:8])
t=open(svg).read()
t=re.sub(r'width="[^"]*" height="[^"]*" viewBox="[^"]*"',f'width="{(x1-x0)*sc}" height="{(y1-y0)*sc}" viewBox="{x0} {y0} {x1-x0} {y1-y0}"',t,count=1)
cairosvg.svg2png(bytestring=t.encode(),write_to=out,background_color='white')
