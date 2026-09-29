from pathlib import Path
import json
import sys
import xml.etree.ElementTree as E
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict): return lua.table_from({k:table(x) for k,x in v.items()})
    if isinstance(v,list): return lua.table_from([table(x) for x in v])
    return v
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
ik=lua.eval("require('hotw/clipIK')")
meta=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
base=E.parse(root/'mod/hotw/rigged/driver.dae').getroot()
def globals_for(xml):
    g=[]
    for b in meta['bones']:
        arr=xml.find(f'.//c:float_array[@id="{b["id"]}_anim_pose_array"]',ns)
        mats=np.fromstring(arr.text,sep=' ').reshape(100,4,4)
        g.append(g[b['parent']-1]@mats if b['parent'] else mats)
    return g
original=globals_for(base)
cfg={s:{'position':[0,0,0],'rotation':[0,0,0]} for s in ('L','R')}
zero,_=ik.build(table(cfg))
for a,b in zip(original,globals_for(E.fromstring(zero))): np.testing.assert_allclose(a[49],b[49],atol=2e-6)
cfg['L']['position']=[.012,-.008,.007]
cfg['R']['position']=[-.009,.004,.008]
cfg['R']['rotation']=[4,-3,6]
xml,report=ik.build(table(cfg)); out=E.fromstring(xml); fixed=globals_for(out)
for section in ('library_geometries','library_controllers'):
    assert E.tostring(base.find('c:'+section,ns))==E.tostring(out.find('c:'+section,ns)),section
names={b['name']:i for i,b in enumerate(meta['bones'])}
for side in ('L','R'):
    u,f,h=[names['DRIVER:RIG_'+p+'_'+side] for p in ('Arm','ForeArm','HAND')]
    # Automatic reach correction may move a sleeve root, but it preserves both
    # segment lengths and keeps the compensation small.
    assert np.max(np.linalg.norm(fixed[u][:,:3,3]-original[u][:,:3,3],axis=1)) < .08
    for a,b in ((u,f),(f,h)):
        np.testing.assert_allclose(np.linalg.norm(fixed[a][:,:3,3]-fixed[b][:,:3,3],axis=1),np.linalg.norm(original[a][:,:3,3]-original[b][:,:3,3],axis=1),atol=2e-6)
    desired=original[h][49,:3,3]+cfg[side]['position']
    np.testing.assert_allclose(fixed[h][49,:3,3],desired,atol=2e-6)
    # Held intervals must rotate the calibrated neutral wrist around the wheel.
    # Released intervals retain authored movement with the base correction.
    for frame in range(100):
        angle=(frame-49)/(50 if frame>=49 else 49)*360
        leading=(angle>=0 and side=='R') or (angle<0 and side=='L')
        def smooth(a,b,x):
            t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
        weight=1-smooth(140 if leading else 110,185 if leading else 155,abs(angle))+smooth(285,345,abs(angle))
        rad=np.radians(angle); c,sn=np.cos(rad),np.sin(rad)
        wheel=np.array([[c,0,sn],[0,1,0],[-sn,0,c]])
        q=original[h][frame,:3,:3]@np.linalg.inv(original[h][49,:3,:3])
        authored=original[h][frame,:3,3]+q@cfg[side]['position']
        target=(1-weight)*authored+weight*(wheel@desired)
        np.testing.assert_allclose(fixed[h][frame,:3,3],target,atol=2e-6)
        if abs(angle)<=105:
            # Position alone is insufficient: a rotated glove moves its fingers
            # off the rim even if the wrist target is exact (the +90 R bug).
            rd=np.eye(3)
            for axis,degrees in enumerate(cfg[side]['rotation']):
                a=np.radians(degrees); c,sn=np.cos(a),np.sin(a)
                r=[np.array([[1,0,0],[0,c,-sn],[0,sn,c]]),
                   np.array([[c,0,sn],[0,1,0],[-sn,0,c]]),
                   np.array([[c,-sn,0],[sn,c,0],[0,0,1]])][axis]
                rd=r@rd
            np.testing.assert_allclose(fixed[h][frame,:3,:3],wheel@rd@original[h][49,:3,:3],atol=2e-6)
            for bone,b in enumerate(meta['bones']):
                parent=bone
                while parent!=h and meta['bones'][parent]['parent']:
                    parent=meta['bones'][parent]['parent']-1
                if parent==h:
                    expected=np.linalg.inv(original[h][49])@original[bone][49]
                    actual=np.linalg.inv(fixed[h][frame])@fixed[bone][frame]
                    np.testing.assert_allclose(actual,expected,atol=3e-6)
assert np.isfinite(np.array(fixed)).all()
assert report['maxShoulderCorrection'] < .08
assert np.isfinite(report['maxWristBend'])
print('PASS: neutral calibration, both IK chains, wrist AND finger grip through +/-105 degrees, bone lengths and unchanged mesh/weights.')

# A high, inboard contact like the reported D-Series pose must not pull the
# elbow through the body or hyperextend the wrist to keep the authored grip.
extreme=json.loads(json.dumps(cfg))
extreme['L']['position']=[-.128,-.085,.229]
_,extreme_report=ik.build(table(extreme))
extreme_debug=ik.debugSkeleton(table(extreme),0)
left_shoulder=np.array([extreme_debug['L']['shoulder'][i] for i in range(1,4)])
left_elbow=np.array([extreme_debug['L']['elbow'][i] for i in range(1,4)])
assert left_elbow[0] >= .04-1e-7
assert left_elbow[2] <= extreme_debug['L']['wrist'][3]-.019
print('PASS: extreme wheel contact keeps the elbow outside and below the hand.')

# User wheel profiles that exposed the issue; check both steering directions.
driver={s:{'position':v,'rotation':[0,0,0]} for s,v in
        [('L',[.03108,-.075,-.05504]),('R',[-.01833,-.085,-.03272])]}
for angle in (-105,-90,-75,0,75,90,105):
    debug=ik.debugSkeleton(table(driver),angle)
    for side in ('L','R'):
        p=debug[side]; sign=1 if side=='L' else -1
        assert sign*p['elbow'][1] >= .04-1e-7,(angle,side)
        assert p['elbow'][3] <= p['wrist'][3]-.019,(angle,side)
print('PASS: saved D-Series grip keeps both elbows low, without forcing excessive lateral spread, in both turns.')

# Fast menu snapshots must match the neutral sample of the final full clip,
# including simultaneous horizontal/vertical/depth offsets and hand rotations.
snapshot,_=ik.build(table(cfg),table({'fixed':True}))
for expected,actual in zip(fixed,globals_for(E.fromstring(snapshot))):
    np.testing.assert_allclose(actual,np.repeat(expected[49:50],100,axis=0),atol=2e-6)
print('PASS: multidimensional menu preview matches final IK pose at every sample.')

# The menu asset contains one exact steering sequence and three additive axis
# ranges. It is built once; native threads scrub these samples while dragging.
editor_xml,_,editor=ik.buildEditor(table(cfg),'L','position')
editor['values']=table(cfg)
editor_root=E.fromstring(editor_xml)
clips=editor_root.findall('.//c:animation_clip',ns)
assert [clip.attrib['id'] for clip in clips]==['hotw_steer','hotw_edit_L_position_1','hotw_edit_L_position_2','hotw_edit_L_position_3']
assert len(editor['clips'])==3
assert editor['steering']['neutral']==49
assert all(editor['clips'][index]['reference'] is None for index in range(1,4))
for bone in meta['bones']:
    pose=editor_root.find(f'.//c:float_array[@id="{bone["id"]}_anim_pose_array"]',ns)
    time=editor_root.find(f'.//c:float_array[@id="{bone["id"]}_anim_time_array"]',ns)
    assert int(pose.attrib['count'])==163*16
    assert int(time.attrib['count'])==163
print('PASS: editor asset packs three native additive axis sequences with the exact steering-neutral blend reference.')

desired=json.loads(json.dumps(cfg))
desired['L']['position']=[cfg['L']['position'][0]-.12,cfg['L']['position'][1]+.025,cfg['L']['position'][2]-.13]
controls=ik.editorPositions(editor,table(desired),0)
composite=ik.debugEditorSkeleton(editor,controls,0)
exact=ik.debugSkeleton(table(desired),0)
np.testing.assert_allclose([composite['L']['wrist'][i] for i in range(1,4)],[exact['L']['wrist'][i] for i in range(1,4)],atol=5e-5)
print('PASS: inverse editor controls make the multiplied additive mesh pose land on the exact IK hand target.')

# Debug geometry uses the same live steering/IK solution and exposes the full
# hierarchy, including finger joints, rather than a neutral arm-only sketch.
debug_neutral=ik.debugSkeleton(table(cfg),0)
debug_turn=ik.debugSkeleton(table(cfg),90)
assert len(debug_turn['bones'])==len(meta['bones'])==55
debug_names={debug_turn['bones'][index]['name'] for index in range(1,56)}
assert any('Finger' in name or 'Thumb' in name for name in debug_names)
assert np.linalg.norm(np.array(list(debug_turn['L']['target'].values()))-np.array(list(debug_neutral['L']['target'].values())))>.01
print('PASS: debug skeleton contains all 55 bones and follows the current steering angle.')
