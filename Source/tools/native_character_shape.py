# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Bake the runtime's constant bind normalization and pose clock offline."""
import re
import xml.etree.ElementTree as E
import numpy as np

Q=lambda tag:'{http://www.collada.org/2005/11/COLLADASchema}'+tag
E.register_namespace('','http://www.collada.org/2005/11/COLLADASchema')


def prepare(doc,meta,runtime_source):
    ids={n.get('id'):n for n in doc.iter() if n.get('id')}
    world,normalized={},{}
    scale=None
    for bone in meta['bones']:
        local=np.fromstring(ids[bone['id']].find(Q('matrix')).text,sep=' ').reshape(4,4)
        name=bone['name'];parent=meta['bones'][bone['parent']-1]['name'] if bone['parent'] else None
        world[name]=world[parent]@local if parent else local
        if scale is None:scale=np.linalg.norm(world[name][:3,0])
        normalized[name]=world[name].copy();normalized[name][:3,:3]/=scale
        matrix=np.linalg.solve(normalized[parent],normalized[name]) if parent else normalized[name]
        ids[bone['id']].find(Q('matrix')).text=' '.join(f'{x:.9g}' for x in matrix.ravel())
    for skin in doc.findall('.//'+Q('skin')):
        joint=skin.find(Q('joints')+'/'+Q('input')+'[@semantic="INV_BIND_MATRIX"]')
        node=ids[joint.get('source')[1:]].find(Q('float_array'))
        values=np.fromstring(node.text,sep=' ').reshape(-1,4,4)
        values[:,:3,:]*=scale
        node.text=' '.join(f'{x:.9g}' for x in values.ravel())
    # Keep one authoritative clock definition: the original renderer's source.
    # This is read only by the export tool, never executed as Python or Lua.
    clock=re.search(r"local clock='([^']+)'",runtime_source).group(1)
    animations=re.search(r'local animations=\[\[(.*?)\]\]',runtime_source,re.S).group(1)
    wrapper=E.fromstring('<root xmlns="http://www.collada.org/2005/11/COLLADASchema">'+clock+animations+'</root>')
    doc.find('.//'+Q('visual_scene')).append(wrapper[0])
    scene_index=list(doc).index(doc.find(Q('scene')))
    for i,node in enumerate(list(wrapper)[1:]):doc.insert(scene_index+i,node)
    return doc
