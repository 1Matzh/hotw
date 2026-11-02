# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Extract skeleton metadata from the shipped rig without changing geometry."""
from pathlib import Path
import json
import xml.etree.ElementTree as E
root = Path(__file__).resolve().parents[1]
ns = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
tree = E.parse(root / 'mod/hotw/rigged/driver.dae')
names = json.loads((root / 'experiments/ac_driver/rigged_export.json').read_text())['bone_names']
reverse = {v: k for k, v in names.items()}
bones = []
def visit(node, parent=0):
    if node.get('type') == 'JOINT':
        bones.append({'id': node.get('id'), 'name': reverse[node.get('id')], 'parent': parent})
        parent = len(bones)
    for child in node.findall('c:node', ns):
        visit(child, parent)
visit(tree.find('.//c:visual_scene', ns))
assert len(bones) == 55
(root / 'mod/hotw/rigged/skeleton.json').write_text(json.dumps({'bones': bones, 'frames': 100, 'neutral': 50}, separators=(',', ':')))
print('Exported 55-bone IK metadata.')
