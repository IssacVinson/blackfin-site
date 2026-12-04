import sys
from PIL import Image, ImageChops
import numpy as np
pre = sys.argv[1] if len(sys.argv)>1 else '/tmp/local'
for n in ['home','experience','about','reserve']:
  for t in ['desktop','mobile']:
    a=Image.open(f'/workspace/blackfin/qa/live-{n}-{t}.png').convert('RGB'); b=Image.open(f'{pre}-{n}-{t}.png').convert('RGB')
    h=min(a.size[1],b.size[1])
    A=np.asarray(a.crop((0,0,a.size[0],h)),dtype=int); B=np.asarray(b.crop((0,0,b.size[0],h)),dtype=int)
    d=np.abs(A-B).max(axis=2)
    rows=(d>40).sum(axis=1)
    bad=np.where(rows>a.size[0]*0.02)[0]
    # group bands
    bands=[]; 
    for y in bad:
        if bands and y-bands[-1][1]<=20: bands[-1][1]=y
        else: bands.append([y,y])
    print(n,t,'live',a.size[1],'dup',b.size[1],'diff-px%%=%.2f'%(100*(d>40).mean()),'bands',[tuple(x) for x in bands][:8])
