# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Independent LBS oracle: neutral suit preserved, moving cuffs follow boots."""
from pathlib import Path
import sys,json,xml.etree.ElementTree as E,tempfile,shutil
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'tools'),str(root/'tools/vendor')]
from read_kn5 import read
from ac_wheel_reference import wheel_reference
from lupa.luajit21 import LuaRuntime
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
folder=root/'mod/hotw/rigged'
meta=json.loads((folder/'skeleton.json').read_text())
names={b['id']:b['name'] for b in meta['bones']}
assert all('DRIVER:RIG_'+part+'_'+side in names.values()for side in ('L','R')for part in ('Leg','Shin','Hill','Foot'))
clip=E.parse(folder/'driver.dae');neutral={}
for b in meta['bones']:
    local=np.fromstring(clip.find(f'.//c:float_array[@id="{b["id"]}_anim_pose_array"]',ns).text,sep=' ').reshape(-1,4,4)[meta['neutral']-1]
    neutral[b['name']]=neutral[meta['bones'][b['parent']-1]['name']]@local if b['parent'] else local
model=read(root/'assets/ac_sdk/driver.kn5')
node=next(n for n in model['nodes'] if n['kind']!=1 and model['materials'][n['material']]['name']=='RT_DriverSuit')
center,basis,radius,_=wheel_reference()
C=np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]])
T=np.eye(4);T[:3,:3]=np.array([[-1,0,0],[0,0,1],[0,1,0]])@basis.T*(.19/radius);T[:3,3]=-T[:3,:3]@center;T=T@C
source_binds=[np.linalg.inv(T@np.linalg.inv(np.array(b['inverse_bind']).reshape(4,4).T)@np.linalg.inv(C)) for b in node['bones']]
source_weights=[];original=[]
for vertex in node['vertices']:
    influences={node['bones'][int(j)]['name']:w for j,w in zip(vertex[15:19],vertex[11:15]) if w>0}
    source_weights.append(influences)
    skin=sum(w*(neutral[node['bones'][int(j)]['name']]@source_binds[int(j)]) for j,w in zip(vertex[15:19],vertex[11:15]) if w>0)
    original.append((skin@T@np.r_[vertex[:3],1])[:3])
original=np.array(original)
doc=E.parse(folder/'fullbody.dae')
skin=doc.find('.//c:controller[@id="rig_hotw_lowerbody0_skin"]/c:skin',ns)
joint_ids=skin.find('c:source/c:Name_array',ns).text.split();joint_names=[names[i] for i in joint_ids]
binds=np.fromstring(skin.find('c:source/c:float_array',ns).text,sep=' ').reshape(-1,4,4)
vertices=np.fromstring(doc.find('.//c:float_array[@id="rig_hotw_lowerbody0_pos_array"]',ns).text,sep=' ').reshape(-1,3)
weight_values=np.fromstring(doc.find('.//c:float_array[@id="rig_hotw_lowerbody0_weights_array"]',ns).text,sep=' ')
counts=np.fromstring(skin.find('c:vertex_weights/c:vcount',ns).text,sep=' ',dtype=int)
pairs=np.fromstring(skin.find('c:vertex_weights/c:v',ns).text,sep=' ',dtype=int).reshape(-1,2)
weights=[];offset=0
for count in counts:
    row={int(j):float(weight_values[w]) for j,w in pairs[offset:offset+count]};offset+=count
    assert 1<=len(row)<=4 and abs(sum(row.values())-1)<1e-6
    weights.append(row)
def deform(frames, inverse):
    return np.array([(sum(w*(frames[joint_names[j]]@inverse[j]) for j,w in row.items())@np.r_[v,1])[:3] for row,v in zip(weights,vertices)])
rest=deform(neutral,binds);matches=[]
for chunk in np.array_split(rest,20):
    distance=np.linalg.norm(chunk[:,None,:]-original[None,:,:],axis=2)
    assert distance.min(axis=1).max()<2e-6,'Reweighting changed the authored neutral suit'
    matches.extend(distance.argmin(axis=1).tolist())
cuffs={};axial={}
for side in ('L','R'):
    ankle=joint_names.index('DRIVER:RIG_Hill_'+side)
    cuffs[side]=[i for i,(row,source) in enumerate(zip(weights,matches)) if row.get(ankle,0)>.999 and source_weights[source].get('DRIVER:RIG_Shin_'+side,0)>.8]
    assert len(cuffs[side])>=10,'Rigid shin cuff still lacks ankle weights'
    k=neutral['DRIVER:RIG_Shin_'+side][:3,3];a=neutral['DRIVER:RIG_Hill_'+side][:3,3];d=a-k
    axial[side]=[(i,float((rest[i]-k)@d/(d@d))) for i,source in enumerate(matches)
                 if source_weights[source].get('DRIVER:RIG_Shin_'+side,0)>.999999
                 and .1<float((rest[i]-k)@d/(d@d))<.94]
    assert len(axial[side])>=20,'Missing independent mid-calf stretch samples'
    foot_joint=joint_names.index('DRIVER:RIG_Foot_'+side)
    for i,source in enumerate(matches):
        if source_weights[source].get('DRIVER:RIG_Foot_'+side,0)>.99:
            assert weights[i].get(ankle,0)>.999 and weights[i].get(foot_joint,0)==0,'Boot toe still follows calf endpoint'
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x) for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x) for x in v])
    return v
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
rig=lua.eval("require('hotw/fullBodyRig')");spec=rig.prepare((folder/'driver.dae').read_text())
def matrix(v):return np.array([v[i] for i in range(1,17)]).reshape(4,4)
native_binds=binds.copy();native_binds[:,:3,:]*=spec.scale
cases=0
for side,extension in ((side,extension)for side in ('L','R')for extension in (0,1)):
    ankle_index=spec.legs[side].ankle;rest_foot=matrix(spec.rest[ankle_index])
    sole=np.array([spec.feet[side].position[i] for i in range(1,4)])
    toe=(rest_foot@np.r_[sole,1])[:3]
    for depth in (-.7,-.4,-.1,0,.1):
        for yaw in (-25,0,25):
            angle=np.deg2rad(yaw);rotation=np.array([[np.cos(angle),-np.sin(angle),0],[np.sin(angle),np.cos(angle),0],[0,0,1]])
            foot=rest_foot.copy();foot[:3,:3]=rotation@rest_foot[:3,:3];foot[:3,3]=toe+[0,depth,0]-foot[:3,:3]@sole
            _,pose=rig.pose(spec,.5,table(np.eye(4).ravel().tolist()),None,None,0,0,table({side:{'ankle':foot.ravel().tolist()}}),None,None,None,None,None,False,table({'legExtension':extension}))
            frames={b['name']:matrix(pose[i+1]) for i,b in enumerate(meta['bones'])}
            actual=deform(frames,native_binds)
            assert np.isfinite(actual).all()
            shin_name='DRIVER:RIG_Shin_'+side;ankle_name='DRIVER:RIG_Hill_'+side
            base_k=matrix(spec.rest[spec.legs[side].knee])[:3,3];base_a=rest_foot[:3,3]
            k=frames[shin_name][:3,3];a=frames[ankle_name][:3,3]
            delta=frames[shin_name][:3,:3]@np.linalg.inv(matrix(spec.rest[spec.legs[side].knee])[:3,:3])
            for i,t in axial[side]:
                stretched=k+delta@(rest[i]-base_k)+t*((a-k)-delta@(base_a-base_k))
                np.testing.assert_allclose(actual[i],stretched,atol=3e-6,err_msg='Calf bowed instead of stretching axially')
            for i in cuffs[side]:
                j=joint_names.index('DRIVER:RIG_Hill_'+side)
                attached=(frames[joint_names[j]]@native_binds[j]@np.r_[vertices[i],1])[:3]
                assert np.linalg.norm(actual[i]-attached)<.0003,'Calf cuff drifted/overshot its moving boot'
            cases+=1
print(f'PASS: {len(vertices)} neutral suit vertices preserved; {cases} compressed/extended/twisted calf poses keep both cuffs within 0.3 mm of boots; 55 bones.')
print('PASS: mid-calf vertices match affine axial stretch without a rotation-induced fold; boot toes remain rigid to ankles.')
import export_pedal_contacts as exporter
with tempfile.TemporaryDirectory(prefix='hotw-foot-contact-',dir=root/'experiments') as directory:
    exporter.ROOT=Path(directory)
    assert exporter.ROOT.resolve().is_relative_to((root/'experiments').resolve())
    target=exporter.ROOT/'mod/hotw/rigged';target.mkdir(parents=True)
    for name in ('fullbody.dae','fullbody.json','driver.dae','skeleton.json'):shutil.copyfile(folder/name,target/name)
    exporter.foot_contacts()
    actual=json.loads((target/'feet.json').read_text())['contacts']
    expected=json.loads((folder/'feet.json').read_text())['contacts']
    for side in ('L','R'):
        for field in ('position','forward','up','heel'):
            np.testing.assert_allclose(actual[side][field],expected[side][field],atol=2e-7,err_msg='Reweighting changed the measured boot '+field)
print('PASS: regenerated toe/heel contacts unchanged after calf skin preparation.')
