"""B.Cu -2V5 resistance and path from the VREF cap via (158.65,119.7) to the U3 pin 23/25 via(s)."""
import sys,re
src=open(__file__.replace('returnpath','pourdrop')).read()
i=src.index('CASES={'); j=src.index("THT={")
C="CASES={'B_PWR_N2V5':([%s],{(158.65,119.7):1.0})}\n"
exec(src[:i]+C%sys.argv[2]+src[j:])   # 1 A test current: mV = mOhm
