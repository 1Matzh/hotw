# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Read the MessagePack records in an installed CDAE, without modifying it."""
import struct

class Reader:
    def __init__(self, data, offset=0): self.data=data; self.offset=offset
    def raw(self,count):
        out=self.data[self.offset:self.offset+count];self.offset+=count
        if len(out)!=count:raise ValueError('Truncated CDAE record')
        return out
    def number(self,fmt):return struct.unpack('>'+fmt,self.raw(struct.calcsize(fmt)))[0]
    def read(self):
        c=self.number('B')
        if c<128:return c
        if c>=224:return c-256
        if 160<=c<192:return self.raw(c-160).decode('utf-8')
        if 144<=c<160:return [self.read() for _ in range(c-144)]
        if 128<=c<144:return {self.read():self.read() for _ in range(c-128)}
        if c==192:return None
        if c in (194,195):return c==195
        if c in (202,203):return self.number('f' if c==202 else 'd')
        formats={204:'B',205:'H',206:'I',207:'Q',208:'b',209:'h',210:'i',211:'q'}
        if c in formats:return self.number(formats[c])
        if c in (217,218,219,196,197,198):
            n=self.number({217:'B',218:'H',219:'I',196:'B',197:'H',198:'I'}[c]);out=self.raw(n)
            return out.decode('utf-8') if c>=217 else out
        if c in (220,221):return [self.read() for _ in range(self.number('H' if c==220 else 'I'))]
        if c in (222,223):return {self.read():self.read() for _ in range(self.number('H' if c==222 else 'I'))}
        raise ValueError(f'Unsupported MessagePack type {c} at {self.offset}')

def read(data):
    if len(data)<8:raise ValueError('Truncated CDAE')
    version,header_size=struct.unpack('<II',data[:8])
    if version&0xff!=31:raise ValueError('Unsupported CDAE version')
    reader=Reader(data,8);header=reader.read()
    if reader.offset!=8+header_size:raise ValueError('Invalid CDAE header size')
    body=data[reader.offset:]
    if header['compression']:
        import zstandard
        body=zstandard.ZstdDecompressor().decompress(body)
    reader=Reader(body)
    info=[reader.read() for _ in range(6)]
    def vector():
        count,size=reader.read(),reader.read();raw=reader.read()
        if len(raw)!=count*size:raise ValueError('Invalid CDAE vector size')
        return {'count':count,'size':size,'data':raw}
    names='nodes objects subShapeFirstNode subShapeFirstObject subShapeNumNodes subShapeNumObjects defaultRotations defaultTranslations nodeRotations nodeTranslations nodeUniformScales nodeAlignedScales nodeArbitraryScaleFactors nodeArbitraryScaleRots groundTranslations groundRotations objectStates triggers details'.split()
    vectors={name:vector() for name in names}
    strings=[reader.read() for _ in range(reader.read())]
    meshes=[]
    for _ in range(reader.read()):
        kind=reader.read();mesh={'type':kind};meshes.append(mesh)
        if kind==4:continue
        mesh['info']=[reader.read() for _ in range(6)]
        mesh.update({name:vector() for name in 'verts tverts tverts2 colors norms encodedNorms primitives indices tangents'.split()})
        mesh['vertsPerFrame'],mesh['flags']=reader.read(),reader.read()
        if kind==1:
            parent=mesh['info'][2]>=0
            if not parent:
                mesh.update({name:vector() for name in ('initialVerts','initialNorms')})
            mesh['initialTransforms']=vector()
            if not parent:
                mesh.update({name:vector() for name in ('vertexIndex','boneIndex','weight','nodeIndex')})
    return header,{'vectors':vectors,'names':strings,'meshes':meshes,'info':info}
