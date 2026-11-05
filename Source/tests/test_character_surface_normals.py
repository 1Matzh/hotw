# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Both glove normal sets must be stable without altering other model data."""
from pathlib import Path
import sys,tempfile,shutil
import xml.etree.ElementTree as E
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from character_surface_normals import polish_robocop_normals,Q
source=root/'mod/hotw/characters/robocop/fullbody.xml'
def geometry_without_normals(data):
    doc=E.fromstring(data)
    for node in doc.findall('.//'+Q('source')):
        if node.get('id','').endswith('_norm'):node.find(Q('float_array')).text='NORMALS'
    return E.tostring(doc)
with tempfile.TemporaryDirectory()as work:
    path=Path(work)/'robocop.xml';shutil.copyfile(source,path)
    before=path.read_bytes();polish_robocop_normals(path);once=path.read_bytes()
    assert geometry_without_normals(before)==geometry_without_normals(once),'Normal repair changed geometry/UVs/weights/rig'
    polish_robocop_normals(path);assert once==path.read_bytes(),'Normal repair is not deterministic/idempotent'
    doc=E.fromstring(once);count=0
    for mesh in doc.findall('.//'+Q('mesh')):
        tri=mesh.find(Q('triangles'))
        if tri.get('material')not in {'hotw_character_robocop_0','hotw_character_robocop_1'}:continue
        normals=next(s for s in mesh.findall(Q('source'))if s.get('id').endswith('_norm'))
        values=np.fromstring(normals.find(Q('float_array')).text,sep=' ').reshape(-1,3)
        assert np.isfinite(values).all();np.testing.assert_allclose(np.linalg.norm(values,axis=1),1,atol=1e-7)
        count+=1
    assert count==4
print('PASS: both glove surfaces and wrist partitions have stable unit normals; shape, topology, UVs, weights and skeleton unchanged.')
