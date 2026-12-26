# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Create a real planar visibility seam instead of the triangulated cuff edge."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import bpy,bmesh,json
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];FOLDER=ROOT/'Source/assets/hotw_driver/substance-painter';PATH=FOLDER/'HOTW_Driver_SharedRig.blend'
backup=ROOT/'Source/backups/driver-before-clean-cuffs.zip'
if not backup.exists():
    with ZipFile(backup,'w',ZIP_DEFLATED)as archive:archive.write(PATH,PATH.name)
bpy.ops.wm.open_mainfile(filepath=str(PATH),load_ui=False,use_scripts=False)
obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig']
if not obj.get('HOTW_clean_cuff_version'):
    rig.data.pose_position='REST';glove=next(i for i,m in enumerate(obj.data.materials)if m.name=='02_Gloves')
    bm=bmesh.new();bm.from_mesh(obj.data);layer=bm.faces.layers.int.get('HOTW_cuff_visibility')or bm.faces.layers.int.new('HOTW_cuff_visibility')
    report=[]
    for side,sign in(('L',1),('R',-1)):
        profile=json.loads((ROOT/'Source/mod/hotw/humanoid/rig.json').read_text());nodes={n['name']:n for n in profile['nodes']}
        def pos(name):return Vector([nodes[name]['bind'][i]for i in(3,7,11)])
        wrist=pos('hand.'+side);axis=(wrist-pos('forearm.'+side)).normalized()
        faces=[f for f in bm.faces if f.material_index==glove and f.calc_center_median().x*sign>0]
        edges={e for f in faces for e in f.edges};boundary=[];welded={}
        # UV/custom-normal splits duplicate vertices. Count geometric edges so
        # those seams are not mistaken for the open proximal cuff boundary.
        for f in faces:
            for e in f.edges:
                key=tuple(sorted(tuple(round(c,5)for c in v.co)for v in e.verts))
                welded.setdefault(key,[]).append(e)
        for copies in welded.values():
            if len(copies)==1:
                boundary.extend(v for v in copies[0].verts if (v.co-wrist).dot(axis)<-.025)
        assert boundary,'No proximal glove boundary: '+side
        distance=max((v.co-wrist).dot(axis)for v in boundary)+.001
        assert -.18<distance<-.02,(side,distance)
        plane=wrist+axis*distance
        verts={v for f in faces for v in f.verts}
        bmesh.ops.bisect_plane(bm,geom=list(verts)+list(edges)+faces,dist=1e-7,plane_co=plane,plane_no=axis,clear_inner=False,clear_outer=False)
        for f in bm.faces:
            if f.material_index==glove and f.calc_center_median().x*sign>0:
                f[layer]=2 if (f.calc_center_median()-plane).dot(axis)<-1e-6 else 1
        report.append({'side':side,'cutBehindWristMetres':-distance,'oldBoundarySpan':max((v.co-wrist).dot(axis)for v in boundary)-min((v.co-wrist).dot(axis)for v in boundary)})
    deform=bm.verts.layers.deform.active
    for v in bm.verts:
        weights=v[deform];total=sum(weights.values())
        if total:
            for key in list(weights.keys()):weights[key]/=total
    bm.to_mesh(obj.data);bm.free();obj.data.update();obj['HOTW_clean_cuff_version']=1
    obj['HOTW_cuff_seams']=json.dumps(report);rig.data.pose_position='POSE'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(PATH),compress=True)
    print('CLEAN CUFFS',json.dumps(report),flush=True)
else:print('Clean cuff seams already authored',flush=True)
