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
reverse.update({'joint_55':'DRIVER:RIG_Eye_L','joint_56':'DRIVER:RIG_Eye_R'})
entries={}
def visit(node,parent=None):
    if node.get('type')=='JOINT':
        id=node.get('id');entries[id]=(reverse[id],parent);parent=id
    for child in node.findall('c:node',ns):visit(child,parent)
visit(tree.find('.//c:visual_scene',ns))
order=sorted(entries,key=lambda id:int(id.split('_')[1]));indices={id:i+1 for i,id in enumerate(order)}
bones=[{'id':id,'name':entries[id][0],'parent':indices.get(entries[id][1],0)}for id in order]
assert len(bones)in(55,57)
(root/'mod/hotw/rigged/skeleton.json').write_text(json.dumps({'bones':bones,'frames':100,'neutral':50},separators=(',',':'))+'\n',encoding='utf-8')
print('Exported',len(bones),'bone IK metadata with stable joint IDs.')
