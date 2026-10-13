"""Continuous full-body IK: fixed shoulders, original palms and seamless skin."""
from pathlib import Path
import sys,json,xml.etree.ElementTree as E
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x) for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x) for x in v])
    return v
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
ik=lua.eval("require('hotw/clipIK')"); rig=lua.eval("require('hotw/fullBodyRig')")
settings={s:{'position':[.025,-.015,0],'rotation':[3,-2,4]} for s in ('L','R')}
settings['arms']={'natural':True,'bend':.08}
calibrated,_=ik.build(table(settings)); spec=rig.prepare(calibrated)
meta=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
doc=E.fromstring(calibrated)
poses=[np.fromstring(doc.find(f'.//c:float_array[@id="{b["id"]}_anim_pose_array"]',ns).text,sep=' ').reshape(-1,4,4) for b in meta['bones']]
def matrix(v):return np.array([v[i] for i in range(1,17)]).reshape(4,4)
def globals_at(frame):
    out=[]
    for i,b in enumerate(meta['bones']):out.append(out[b['parent']-1]@poses[i][frame] if b['parent'] else poses[i][frame])
    return out
neutral=globals_at(49); names={b['name']:i for i,b in enumerate(meta['bones'])}
scale=float(spec.scale)
def normalized(a):
    a=a.copy(); a[:3,:3]/=scale; return a
neutral=[normalized(a) for a in neutral]
for frame in (0,10,25,49,60,75,90,99):
    authored=[normalized(a) for a in globals_at(frame)]
    for angle in (0,.3,-.7,1.8):
        c,s=np.cos(angle),np.sin(angle)
        wheel=np.array([[c,0,s,.4],[0,1,0,-.2],[-s,0,c,.3],[0,0,0,1]])
        for shift in ([0,0,0],[.4,-.2,.3],[-1.8,.75,-.3],[0,0,3]):
            wheel[:3,3]=shift
            locals_,world=rig.pose(spec,frame/99,table(wheel.ravel().tolist()),None,None,0)
            recomposed=[]
            for i,b in enumerate(meta['bones']):
                actual=matrix(world[i+1]); local=matrix(locals_[i+1])
                recomposed.append(recomposed[b['parent']-1]@local if b['parent'] else local)
                np.testing.assert_allclose(recomposed[-1],actual,atol=2e-7)
                if not spec.sides[i+1]:np.testing.assert_allclose(actual,neutral[i],atol=2e-7)
                if 'RIG_HAND_' in b['name'] or 'HAND_' in b['name'] or 'RIG_ForeArm_END_' in b['name']:
                    np.testing.assert_allclose(actual,wheel@authored[i],atol=2e-7)
            for side in ('L','R'):
                i=names['DRIVER:RIG_Arm_'+side]
                np.testing.assert_allclose(matrix(world[i+1])[:3,3],neutral[i][:3,3],atol=2e-7)
ident=table(np.eye(4).ravel().tolist())
# Width moves both elbows along the seated driver's lateral axis, independent
# of wheel rotation/translation. Body, shoulders, palms and fingers stay fixed.
lateral=np.array([spec.lateral[n] for n in range(1,4)])
for frame in range(0,100,5):
    for shift in (0,.5,3):
        wheel=np.array([[0,-1,0,0],[1,0,0,-shift],[0,0,1,shift*.2],[0,0,0,1]])
        wheel_arg=table(wheel.ravel().tolist())
        _,base=rig.pose(spec,frame/99,wheel_arg,None,None,0)
        for width in (-.25,-.1,0,.15,.25):
            locals_,widened=rig.pose(spec,frame/99,wheel_arg,None,None,0,width)
            for side,sign in (('L',1),('R',-1)):
                e=names['DRIVER:RIG_ForeArm_'+side]+1
                delta=matrix(widened[e])[:3,3]-matrix(base[e])[:3,3]
                np.testing.assert_allclose(delta,lateral*width*sign,atol=2e-7)
                for name in ('DRIVER:RIG_Arm_','DRIVER:RIG_HAND_'):
                    i=names[name+side]+1
                    np.testing.assert_allclose(matrix(widened[i])[:3,3],matrix(base[i])[:3,3],atol=2e-7)
            for i,b in enumerate(meta['bones']):
                actual=matrix(widened[i+1]); assert np.isfinite(actual).all()
                if not spec.sides[i+1] or 'HAND_' in b['name'] or 'RIG_ForeArm_END_' in b['name']:
                    np.testing.assert_allclose(actual,matrix(base[i+1]),atol=2e-7)
                parent=matrix(widened[b['parent']]) if b['parent'] else np.eye(4)
                np.testing.assert_allclose(parent@matrix(locals_[i+1]),actual,atol=2e-7)
_,a=rig.pose(spec,49.4999/99,ident,None,None,0); _,b=rig.pose(spec,49.5001/99,ident,None,None,0)
for side in ('L','R'):
    i=names['DRIVER:RIG_HAND_'+side]+1
    assert np.linalg.norm(matrix(a[i])-matrix(b[i]))<.001
edit_xml,_,edit=ik.buildEditor(table(settings),'L','position'); edit['values']=table(settings)
positions=ik.editorPositions(edit,table(settings),48); edited=rig.prepare(edit_xml)
_,actual=rig.pose(edited,.55,ident,edit,positions,48); expected=ik.debugEditorSkeleton(edit,positions,48).globals
for side in ('L','R'):
    i=names['DRIVER:RIG_HAND_'+side]+1
    np.testing.assert_allclose(matrix(actual[i]),normalized(matrix(expected[i])),atol=2e-7)
# Editor pose reuse must invalidate when a slider or steering changes.
positions[1]=positions[1]+.015
for angle in (48,83):
    _,actual=rig.pose(edited,.55,ident,edit,positions,angle)
    expected=ik.debugEditorSkeleton(edit,positions,angle).globals
    for side in ('L','R'):
        i=names['DRIVER:RIG_HAND_'+side]+1
        np.testing.assert_allclose(matrix(actual[i]),normalized(matrix(expected[i])),atol=2e-7)
shape=E.fromstring(rig.shape())
# Native node setters omit scale. Baking it into inverse binds must preserve
# the complete skin deformation, including vertices shared at the shoulders.
source=E.parse(root/'mod/hotw/rigged/fullbody.dae')
def bind_globals(document):
    out=[]
    native_bones=meta['bones']
    for b in native_bones:
        a=np.fromstring(document.find(f'.//c:node[@id="{b["id"]}"]/c:matrix',ns).text,sep=' ').reshape(4,4)
        out.append(out[b['parent']-1]@a if b['parent'] else a)
    return out
before,after=bind_globals(source),bind_globals(shape)
for skin in source.findall('.//c:skin',ns):
    joints=skin.find('c:source/c:Name_array',ns).text.split()
    for array in skin.findall('c:source/c:float_array',ns):
        if not array.attrib['id'].endswith('_binds_array'):continue
        converted=shape.find(f'.//c:float_array[@id="{array.attrib["id"]}"]',ns)
        old=np.fromstring(array.text,sep=' ').reshape(-1,4,4)
        new=np.fromstring(converted.text,sep=' ').reshape(-1,4,4)
        assert len(old)==len(joints)
        native_bones=meta['bones']
        ids={b['id']:i for i,b in enumerate(native_bones)}
        for n,name in enumerate(joints):
            i=ids[name]
            np.testing.assert_allclose(after[i]@new[n],before[i]@old[n],atol=2e-6)
assert len(shape.findall('.//c:channel',ns))==1
assert shape.find('.//c:channel',ns).attrib['target']=='hotw_pose_clock/transform'
assert json.loads((root/'mod/hotw/rigged/fullbody.json').read_text())['armSeamTrianglesDropped']==0
print('PASS: 128 steering cases and 300 elbow-width cases; fixed body/shoulders, exact palms/fingers, continuous pose/editor and intact seams.')
