# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Read shader parameters without changing the authoring materials."""
def material_info(mat):
    shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    inputs = {}
    for socket in shader.inputs:
        value = socket.default_value
        try:
            value = list(value)
        except TypeError:
            pass
        inputs[socket.name] = {'value': value,
            'links': [{'node': l.from_node.name, 'socket': l.from_socket.name}
                      for l in socket.links]}
    return {'name': mat.name, 'inputs': inputs,
            'nodes': [{'name': n.name, 'type': n.type,
                       'image': n.image.filepath if n.type == 'TEX_IMAGE' and n.image else None}
                      for n in mat.node_tree.nodes],
            'links': [[l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name]
                      for l in mat.node_tree.links]}

