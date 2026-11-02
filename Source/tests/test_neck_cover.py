# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""The first-person cover must seal the opening with matching skinned edges."""
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as E
import numpy as np

root=Path(__file__).resolve().parents[1]
doc=E.parse(root/'mod/hotw/rigged/fullbody.dae')
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}

def mesh(name):
    def array(suffix):
        return np.fromstring(doc.find(f'.//c:float_array[@id="{name}_{suffix}_array"]',ns).text,sep=' ')
    positions=array('pos').reshape(-1,3)
    keys=[tuple(round(float(x),7) for x in p) for p in positions]
    triangles=doc.find(f'.//c:geometry[@id="{name}"]/c:mesh/c:triangles/c:p',ns)
    faces=np.fromstring(triangles.text,sep=' ',dtype=int).reshape(-1,3)[:,0].reshape(-1,3)
    edges=Counter(tuple(sorted((keys[a],keys[b]))) for f in faces for a,b in zip(f,np.roll(f,-1)))
    skin=doc.find(f'.//c:controller[@id="{name}_skin"]/c:skin',ns)
    joints=skin.find('c:source/c:Name_array',ns).text.split()
    counts=[int(n) for n in skin.find('c:vertex_weights/c:vcount',ns).text.split()]
    pairs=np.fromstring(skin.find('c:vertex_weights/c:v',ns).text,sep=' ',dtype=int).reshape(-1,2)
    weights=array('weights'); influences=[]; offset=0
    for count in counts:
        values={joints[j]:float(weights[w]) for j,w in pairs[offset:offset+count]}
        assert abs(sum(values.values())-1)<1e-6
        influences.append(values); offset+=count
    return positions,keys,edges,influences

body=mesh('rig_hotw_body0'); cover=mesh('rig_hotw_neck_cover0')
boundary={edge for edge,count in cover[2].items() if count==1}
assert len(boundary)==14 and all(count<=2 for count in cover[2].values())
assert all(body[2][edge]==1 for edge in boundary), 'Cover leaves a gap or overlaps the wrong body edge'
for index,key in enumerate(cover[1]):
    if not any(key in edge for edge in boundary):continue
    matches=[i for i,k in enumerate(body[1]) if k==key]
    assert matches
    for i in matches:
        assert cover[3][index].keys()==body[3][i].keys()
        for bone,weight in cover[3][index].items():
            assert abs(weight-body[3][i][bone])<1e-7, 'Cover separates from suit during skinning'
assert np.isfinite(cover[0]).all()
print('PASS: all 14 neck boundary edges closed; exact border positions and skin weights; finite cover geometry.')
