# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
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
for name in ('lever_mask_overlay','mask_debug_off'):
    path=args.evidence/f'{name}.png'
    if not path.exists():continue
    rgb=np.asarray(Image.open(path).convert('RGB'))/255
    green=(rgb[:,:,1]>.4)&(rgb[:,:,1]>rgb[:,:,0]+.15)&(rgb[:,:,1]>rgb[:,:,2]+.05)
    assert green.mean()>.025,f'{name}: overlay constant inactive or cached old shader'
    out[name]={'highlightFraction':float(green.mean())}
(args.evidence/'image-check.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out,indent=2))
