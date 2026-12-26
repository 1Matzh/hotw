# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Check actual glove borders and rigid armor roll weights in exported skins."""
from pathlib import Path
from collections import Counter
import json,sys,xml.etree.ElementTree as E
import numpy as np
ROOT=Path(__file__).resolve().parents[2];MOD=ROOT/'Source/mod';sys.path.insert(0,str(ROOT/'Source/tools'))
from inspect_shared_components import skin_data
profile=json.loads((MOD/'hotw/humanoid/rig.json').read_text());names=[n['name']for n in profile['nodes']];bind=np.array([n['bind']for n in profile['nodes']]).reshape(-1,4,4)
doc=E.parse(MOD/'hotw/humanoid/driver.xml').getroot()
for side in ('L','R'):
    wrist=bind[names.index('hand.'+side),:3,3];axis=wrist-bind[names.index('forearm.'+side),:3,3];axis/=np.linalg.norm(axis)
    border=[]
    for skin,mesh,points,rows,triangles in skin_data(doc):
        if 'gloves_'+side not in skin.get('source'):continue
        keys=[tuple(np.round(p,5))for p in points];counts=Counter()
        for face in triangles:
            for a,b in zip(face,np.roll(face,-1)):counts[tuple(sorted((keys[a],keys[b])))]+=1
        for edge,count in counts.items():
            if count==1:
                border.extend(np.dot(np.array(p)-wrist,axis)for p in edge if np.dot(np.array(p)-wrist,axis)<-.015)
    assert border,side
    cuts=json.loads((MOD/'hotw/humanoid/fullbody.json').read_text())['gloveCuffCuts']
    plane=-next(c['cutBehindWristMetres']for c in cuts if c['side']==side)
    assert min(border)>=plane-.00003,(side,'Glove vertices protrude past the cuff cut',min(border),plane)
    assert sum(abs(v-plane)<.00003 for v in border)>=10,(side,'Missing planar cuff ring')
for cid in ('dummy_robot','robocop'):
    for _,_,_,rows,_ in skin_data(E.parse(MOD/f'hotw/characters/{cid}/fullbody.xml').getroot()):
        assert not any(names[j].startswith('forearm_twist.')and w>1e-6 for row in rows for j,w in row.items()),cid
print('PASS: both isolated glove cuffs have planar borders; mechanical forearms keep rigid hinge weights.')
