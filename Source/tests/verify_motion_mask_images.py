"""Reject shader fallback images; glove detail is inspected in native captures."""
from pathlib import Path
import argparse,json
import numpy as np
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);args=p.parse_args()
images={name:np.asarray(Image.open(args.evidence/f'mask_{name}.png').convert('RGB'))/255 for name in ('unprotected','protected','reference')}
out={}
for name,rgb in images.items():
    yellow=(rgb[:,:,0]>.9)&(rgb[:,:,1]>.9)&(rgb[:,:,2]<.1)
    assert yellow.mean()<.02,f'{name}: fallback/diagnostic yellow output'
    assert rgb.std()>.05,f'{name}: empty capture'
    out[name]={'size':list(rgb.shape[:2]),'fallbackFraction':float(yellow.mean())}
(args.evidence/'image-check.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out,indent=2))
