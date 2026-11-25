"""Task 4.2 iteration 2 (user choice 2b): swap the two U8 channels in usb.kicad_sch by swapping label text only.
After: U8.1=D-, U8.3=D+, U8.4=UD+, U8.6=UD-. Net names unchanged."""
import re,sys
p=sys.argv[1]+'/usb.kicad_sch';t=open(p).read()
for old,new,xy in(('D+','D-','123.19 55.88'),('D-','D+','123.19 60.96'),('UD+','UD-','146.05 55.88'),('UD-','UD+','146.05 60.96')):
    pat=re.compile(r'(\(label )"'+re.escape(old)+r'"(\n\t\t\(at '+re.escape(xy)+r' \d+\))')
    assert len(pat.findall(t))==1,(old,xy)
    t=pat.sub(lambda m:m.group(1)+f'"@{new}@"'+m.group(2),t)
t=t.replace('"@','"').replace('@"','"')
open(p,'w').write(t)
