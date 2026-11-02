# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Local KN5 v5/v6 inspection. No writes to the game installation.
Format references: github.com/RaduMC/kn5-converter and github.com/gro-ove/actools.
"""
import struct
from pathlib import Path

class Reader:
    def __init__(self, path):
        self.data = Path(path).read_bytes()
        self.offset = 0

    def take(self, length):
        if length < 0 or self.offset + length > len(self.data):
            raise ValueError(f'Invalid length {length} at {self.offset}')
        result = self.data[self.offset:self.offset + length]
        self.offset += length
        return result

    def unpack(self, fmt):
        return struct.unpack('<' + fmt, self.take(struct.calcsize('<' + fmt)))

    def integer(self):
        return self.unpack('I')[0]

    def text(self):
        return self.take(self.integer()).decode('utf-8')

def read(path):
    r = Reader(path)
    if r.take(6) != b'sc6969':
        raise ValueError('Not an ordinary KN5 file')
    version = r.integer()
    if version not in (5, 6):
        raise ValueError(f'Unsupported KN5 version {version}')
    if version == 6:
        r.integer()
    textures = {}
    for _ in range(r.integer()):
        r.integer()
        name = r.text()
        textures[name] = r.take(r.integer())
    materials = []
    for _ in range(r.integer()):
        material = {'name': r.text(), 'shader': r.text()}
        blend_mode,alpha_tested,depth_mode=r.unpack('BBi')
        material.update(blendMode=blend_mode,alphaTested=bool(alpha_tested),depthMode=depth_mode)
        properties = {}
        for _ in range(r.integer()):
            name = r.text()
            properties[name] = r.unpack('10f')
        mappings = {}
        for _ in range(r.integer()):
            name = r.text()
            r.integer()
            mappings[name] = r.text()
        material.update(properties=properties, mappings=mappings)
        materials.append(material)
    nodes = []
    def node(parent=None):
        kind, name, children = r.integer(), r.text(), r.integer()
        r.take(1)
        n = {'kind': kind, 'name': name, 'parent': parent}
        nodes.append(n)
        if kind == 1:
            n['matrix'] = r.unpack('16f')
        elif kind in (2, 3):
            r.take(3)
            if kind == 3:
                n['bones'] = [{'name': r.text(), 'inverse_bind': r.unpack('16f')}
                              for _ in range(r.integer())]
            n['vertices'] = [r.unpack('19f' if kind == 3 else '11f')
                             for _ in range(r.integer())]
            count = r.integer()
            n['indices'] = r.unpack(f'{count}H')
            n['material'] = r.integer()
            r.take(12 if kind == 3 else 29)
        else:
            raise ValueError(f'Unknown node type {kind} at {r.offset}')
        for _ in range(children):
            node(name)
    node()
    if r.offset != len(r.data):
        raise ValueError(f'Trailing data: {len(r.data)-r.offset} bytes')
    return {'version': version, 'textures': textures, 'materials': materials, 'nodes': nodes}

if __name__ == '__main__':
    import sys
    model = read(sys.argv[1])
    print('Version:', model['version'])
    for n in model['nodes']:
        if n['kind'] == 3:
            print(n['name'], 'vertices:', len(n['vertices']), 'bones:', len(n['bones']))
            print('Sample weights / bone IDs:', n['vertices'][0][11:])
