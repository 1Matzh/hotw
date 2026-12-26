# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Close the native open neckline with a small, independently skinned cloth lining."""
import bpy, json, math
from mathutils import Vector


def add_lining(obj, rig, out):
    patch=json.loads((out/'collar-uv.json').read_text())
    px,py,pw,ph=patch['pixels'];resolution=patch['resolution']
    neck=rig.data.bones['mixamorig6_Neck'].head_local
    head=rig.data.bones['mixamorig6_Head'].head_local
    rows=[(1.510,.053,.046),(1.540,.050,.046),(1.570,.048,.046),(1.610,.047,.045),(1.645,.046,.044)]
    segments=40;points=[];faces=[];uvs=[]
    for row,(height,rx,ry)in enumerate(rows):
        blend=max(0,min(1,(height-neck.z)/(head.z-neck.z)))
        center=neck.lerp(head,blend)
        for column in range(segments+1):
            angle=math.tau*column/segments
            points.append((center.x+rx*math.cos(angle),center.y+ry*math.sin(angle),height))
            uvs.append(((px+pw*column/segments)/resolution,1-(py+ph*(1-row/(len(rows)-1)))/resolution))
    for row in range(len(rows)-1):
        for column in range(segments):
            a=row*(segments+1)+column;b=a+1;c=b+segments+1;d=c-1
            faces.append((a,b,c,d))
    mesh=bpy.data.meshes.new('Continuous woven neck lining');mesh.from_pydata(points,[],faces);mesh.update()
    lining=bpy.data.objects.new('HOTW collar lining',mesh);bpy.context.collection.objects.link(lining)
    mesh.materials.append(obj.data.materials[0])
    for face in mesh.polygons:face.use_smooth=True
    normals=[]
    for row,(_,rx,ry)in enumerate(rows):
        for column in range(segments+1):
            angle=math.tau*column/segments;normals.append(Vector((math.cos(angle)/rx,math.sin(angle)/ry,0)).normalized())
    mesh.normals_split_custom_set_from_vertices(normals)
    source=mesh.uv_layers.new(name='SOURCE_UV');target=mesh.uv_layers.new(name='HOTW_UV')
    for loop in mesh.loops:source.data[loop.index].uv=(.5,.5);target.data[loop.index].uv=uvs[loop.vertex_index]
    for name,values in [('HOTW_REFERENCE_REST',points),('HOTW_REFERENCE_DELTA',[(0,0,0)]*len(points)),('HOTW_REFERENCE_GLOVE',[(0,0,0)]*len(points))]:
        attr=mesh.attributes.new(name,'FLOAT_VECTOR','POINT');attr.data.foreach_set('vector',[x for p in values for x in p])
    normal=mesh.attributes.new('HOTW_REFERENCE_NORMAL','FLOAT_VECTOR','POINT');normal.data.foreach_set('vector',[x for v in mesh.vertices for x in v.normal])
    identity=mesh.attributes.new('HOTW_NATIVE_VERTEX','INT','POINT');identity.data.foreach_set('value',[-1]*len(points))
    added=mesh.attributes.new('HOTW_REFERENCE_ADDED','INT','POINT');added.data.foreach_set('value',[1]*len(points))
    groups={name:lining.vertex_groups.new(name=name)for name in ('mixamorig6_Spine2','mixamorig6_Neck','mixamorig6_Head')}
    for i,p in enumerate(points):
        z=p[2];head_weight=max(0,min(1,(z-1.570)/.065));spine_weight=.35*max(0,min(1,(1.550-z)/.040))
        for name,weight in [('mixamorig6_Spine2',spine_weight),('mixamorig6_Neck',1-head_weight-spine_weight),('mixamorig6_Head',head_weight)]:
            if weight>0:groups[name].add([i],weight,'REPLACE')
    bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);lining.select_set(True);bpy.context.view_layer.objects.active=obj;bpy.ops.object.join()
    obj.data.uv_layers.active=obj.data.uv_layers['HOTW_UV']
    obj['HOTW_reference_lining_vertices']=len(points)
    return len(points)
