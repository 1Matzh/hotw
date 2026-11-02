# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Offline grip extraction keeps prop-local scale, not the DAE object's pivot."""
from pathlib import Path
import json,sys
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from export_shifter_contacts import grip,extract
floor=np.array([[0,0,0],[0,0,.2]]+[[x,y,z]for x in [-.02,.02]for y in [-.02,.02]for z in [.22,.26]])
assert np.allclose(grip(floor,np.eye(3),'test_shifter_M'),[0,0,.24])
column=np.array([[0,0,0],[-.1,0,0]]+[[x,y,z]for x in [-.22,-.18]for y in [-.025,.025]for z in [-.02,.02]])
column=np.vstack([column,[[x,y,z]for x in [0,.02]for y in [-.045,.045]for z in [-.045,.045]]])
assert np.linalg.norm(grip(column,np.eye(3),'test_shifter_column')-[-.2,0,0])<.025
points=' '.join(str(v)for v in(floor*100).ravel())
raw=f'''<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema"><asset><up_axis>Z_UP</up_axis></asset>
<library_geometries><geometry id="geo"><mesh><source id="p"><float_array>{points}</float_array><technique_common><accessor stride="3"/></technique_common></source><vertices id="v"><input semantic="POSITION" source="#p"/></vertices></mesh></geometry></library_geometries>
<library_visual_scenes><visual_scene><node name="test_shifter_M"><translate>300 400 500</translate><rotate>0 0 1 90</rotate><scale>.01 .01 .01</scale><instance_geometry url="#geo"/></node></visual_scene></library_visual_scenes></COLLADA>'''.encode()
assert np.allclose(extract(raw,{'test_shifter_M'})['test_shifter_M'],[0,0,.24]),'Baked pivot/rotation twice'
doc=json.loads((root/'mod/hotw/shifterContacts.json').read_text())
assert len(doc['props'])>=44
for name,point in doc['props'].items():
    assert len(point)==3 and np.isfinite(point).all()and np.linalg.norm(point)<3,name
    assert name in doc['sources'],name
print('PASS: floor/column grip regions, imported scale, no double pivot/rotation, 44 finite documented prop contacts')
