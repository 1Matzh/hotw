# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Prevent a second static driver from appearing when native visibility resets."""
from pathlib import Path
import json
import xml.etree.ElementTree as E
root=Path(__file__).resolve().parents[1]/'mod/hotw'
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
anchor=E.parse(root/'arms_vehicle.dae')
nodes=anchor.findall('.//c:visual_scene/c:node',ns)
assert len(nodes)==1 and nodes[0].get('name')=='hotw_arms_prop'
positions=[float(v) for v in anchor.find('.//c:source[@id="positions"]/c:float_array',ns).text.split()]
assert len(positions)==9 and max(abs(v) for v in positions)<=1e-5,'The anchor must contain no visible arms/gloves'
bindings=anchor.findall('.//c:instance_material',ns)
assert len(bindings)==1 and bindings[0].get('symbol')=='hotw_anchor'
materials=json.loads((root/'main.materials.json').read_text())
material=materials['hotw_anchor']
assert material['translucent'] and material['Stages'][0]['diffuseColor'][3]==0
assert material['castShadows'] is False
assert E.parse(root/'rigged/driver.dae').findall('.//c:controller',ns)
for name in ('hotw_gloves','hotw_sleeves'):
    stage=materials[name]['Stages'][0]
    assert stage.get('baseColorFactor',stage.get('diffuseColor'))[3]==1
print('PASS: cabin helper contains no static driver, remains transparent and casts no shadow; animated driver preserved.')
