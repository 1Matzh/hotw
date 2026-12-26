# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Small inspectable Blender material graph helpers."""
import bpy

class Nodes:
    def __init__(self, tree):
        self.tree = tree
        self.nodes = tree.nodes

    def node(self, kind, label=''):
        n = self.nodes.new('NodeGroupOutput' if kind=='GroupOutput' else 'ShaderNode' + kind)
        if label:
            n.name = n.label = label
        return n

    def set(self, node, index, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, node.inputs[index])
        else:
            node.inputs[index].default_value = value

    def math(self, operation, a, b=None, label=''):
        n = self.node('Math', label)
        n.operation = operation
        self.set(n, 0, a)
        if b is not None:
            self.set(n, 1, b)
        return n.outputs[0]

    def vector(self, operation, a, b=None):
        n = self.node('VectorMath')
        n.operation = operation
        self.set(n, 0, a)
        if b is not None:
            self.set(n, 'Scale' if operation=='SCALE' else 1, b)
        return n.outputs['Value' if operation in ('DOT_PRODUCT','LENGTH','DISTANCE') else 'Vector']

    def mix(self, factor, a, b, label=''):
        n = self.node('MixRGB', label)
        for i,v in enumerate((factor,a,b)):
            self.set(n,i,v)
        return n.outputs[0]

    def attr(self, name, socket='Fac'):
        n = self.node('Attribute', name)
        n.attribute_name = name
        return n.outputs[socket]

    def noise(self, coord, scale, detail=2, roughness=.65):
        n = self.node('TexNoise')
        self.set(n,'Vector',coord)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = roughness
        return n.outputs['Fac']

    def ramp(self, value, low, high):
        n = self.node('MapRange')
        n.interpolation_type = 'SMOOTHSTEP'
        for k,v in [('Value',value),('From Min',low),('From Max',high),('To Min',0.),('To Max',1.)]:
            self.set(n,k,v)
        return n.outputs[0]

    def line(self, distance, width, edge=.00015):
        return self.math('SUBTRACT',1.,self.ramp(self.math('ABSOLUTE',distance),width,width+edge))

    def add(self,*values):
        result=values[0]
        for v in values[1:]: result=self.math('ADD',result,v)
        return result

    def mul(self,*values):
        result=values[0]
        for v in values[1:]: result=self.math('MULTIPLY',result,v)
        return result

    def maximum(self,*values):
        result=values[0]
        for v in values[1:]: result=self.math('MAXIMUM',result,v)
        return result

def layout(tree):
    """Keep source graphs inspectable: automatic dependency columns, named layers."""
    depths={}
    def depth(n,stack=()):
        if n.name in depths:return depths[n.name]
        if n.name in stack:return 0
        parents=[s.links[0].from_node for s in n.inputs if s.is_linked]
        depths[n.name]=max((depth(p,stack+(n.name,))+1 for p in parents),default=0)
        return depths[n.name]
    counts={}
    for n in tree.nodes:
        col=depth(n); row=counts.get(col,0);counts[col]=row+1
        n.location=(col*210,-row*150)

