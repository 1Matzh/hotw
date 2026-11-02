# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Validate the actual exported skeleton/skin/clip plus Blender skin comparison."""
from pathlib import Path
import json
import xml.etree.ElementTree as E
root=Path(__file__).resolve().parents[1]
doc=E.parse(root/'mod/hotw/rigged/driver.dae')
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
ids={n.attrib['id'] for n in doc.iter() if 'id' in n.attrib}
assert len(doc.findall('.//c:node[@type="JOINT"]',ns))==55
assert len(doc.findall('.//c:controller',ns))==2 # Glove/sleeve materials share one rig.
assert len(doc.findall('.//c:animation_clip',ns))==1
for node in doc.iter():
    for key in ('source','url'):
        value=node.get(key,'')
        if value.startswith('#'): assert value[1:] in ids,value
for skin in doc.findall('.//c:skin',ns):
    vw=skin.find('c:vertex_weights',ns)
    counts=list(map(int,vw.find('c:vcount',ns).text.split()))
    pairs=list(map(int,vw.find('c:v',ns).text.split()))
    assert len(counts)==int(vw.get('count'))
    assert len(pairs)==sum(counts)*2 and all(c>0 for c in counts)
for anim in doc.findall('.//c:animation',ns):
    channel=anim.find('c:channel',ns)
    assert channel.get('target').split('/')[0] in ids
report=json.loads((root/'experiments/ac_driver/rigged_export.json').read_text())
assert report['frames']==100 and report['max_skin_error_m']<.0001
print('PASS: 55 joints, shared skeleton, skin weights, references, 100-frame clip and Blender deformation comparison.')
