"""svgcrop.py SVG X0 Y0 X1 Y1 PX_PER_MM OUT.png [title] [marks: x,y,r;...]  -- crop a kicad-cli page-mode SVG (board mm coords)."""
import sys, re, io
import cairosvg
from PIL import Image, ImageDraw

svg, x0, y0, x1, y1, ppm, out = sys.argv[1], *map(float, sys.argv[2:7]), sys.argv[7]
title = sys.argv[8] if len(sys.argv) > 8 else ''
marks = []
if len(sys.argv) > 9 and sys.argv[9]:
    for m in sys.argv[9].split(';'):
        a = m.split(',')
        marks.append((float(a[0]), float(a[1]), float(a[2]), a[3] if len(a) > 3 else ''))
s = open(svg).read()
w, h = x1 - x0, y1 - y0
s = re.sub(r'width="[^"]*" height="[^"]*" viewBox="[^"]*"',
           'width="%dpx" height="%dpx" viewBox="%.4f %.4f %.4f %.4f"' % (int(w * ppm), int(h * ppm), x0, y0, w, h), s, count=1)
png = cairosvg.svg2png(bytestring=s.encode(), background_color='white')
im = Image.open(io.BytesIO(png)).convert('RGB')
d = ImageDraw.Draw(im)
for (mx, my, r, lab) in marks:
    cx, cy = (mx - x0) * ppm, (my - y0) * ppm
    d.ellipse([cx - r * ppm, cy - r * ppm, cx + r * ppm, cy + r * ppm], outline=(0, 160, 255), width=2)
    if lab:
        d.text((cx + r * ppm + 3, cy - 6), lab, fill=(0, 100, 200))
# scale bar 1 mm
d.line([(10, im.height - 12), (10 + ppm, im.height - 12)], fill=(0, 0, 0), width=3)
d.text((12, im.height - 28), '1 mm', fill=(0, 0, 0))
if title:
    d.rectangle([0, 0, im.width, 16], fill=(255, 255, 255))
    d.text((4, 2), title, fill=(0, 0, 0))
im.save(out)
print(out, im.size)
