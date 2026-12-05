# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Verify both HOTW skin profiles across pedal, steering and scale changes."""
from pathlib import Path
import json,sys,xml.etree.ElementTree as E
import numpy as np
ROOT=Path(__file__).resolve().parents[2];MOD=ROOT/'Source/mod';sys.path.insert(0,str(ROOT/'Source/tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
 if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
 if isinstance(v,list):return lua.table_from([table(x)for x in v])
 return v
def matrix(v):return np.array([v[i]for i in range(1,17)]).reshape(4,4)
lua.globals().jsonReadFile=lambda p:table(json.loads((MOD/p.lstrip('/')).read_text(encoding='utf-8')))
lua.globals().readFile=lambda p:(MOD/p.lstrip('/')).read_text(encoding='utf-8')
lua.execute("package.path=.....'/?.lua;'..package.path",str(MOD/'lua/common').replace('\\','/'))
for p in(MOD/'lua').rglob('*.lua'):lua.execute('assert(loadfile(...))',str(p))
ik=lua.eval("require('hotw/clipIK')");body=lua.eval("require('hotw/fullBodyRig')");skin=lua.eval("require('hotw/humanoidSkin')")
calibrated=ik.build(table({s:{'position':[0,0,0],'rotation':[0,0,0]}for s in('L','R')}));calibrated=calibrated[0]if isinstance(calibrated,tuple)else calibrated
profile=json.loads((MOD/'hotw/humanoid/rig.json').read_text());ids=[n['id']for n in profile['nodes']];names={n['name']:i+1 for i,n in enumerate(profile['nodes'])};assert len(ids)==74
catalog=json.loads((MOD/'hotw/characters.json').read_text())['characters'];Q=lambda t:'{http://www.collada.org/2005/11/COLLADASchema}'+t
motion_ids={node['id'] for node in json.loads((MOD/'hotw/motion/skeleton.json').read_text())['bones']}
assert len(motion_ids)==57
for c in catalog:
 doc=E.parse(MOD/c['model'].lstrip('/')).getroot()
 original=c.get('originalSkin',False)
 meta=json.loads((MOD/c['meshes'].lstrip('/')).read_text())
 assert c['skeleton']==meta['skeletonProfile']==('hotw-motion-original-skin' if original else 'hotw-humanoid-v4')
 assert meta['boneCount']==(57 if original else 74)
 for controller in doc.findall('.//'+Q('controller')):
  joints=controller.find('.//'+Q('Name_array')).text.split()
  assert (set(joints)<=motion_ids if original else joints==ids),c['id']
 assert 'DRIVER:'not in E.tostring(doc,encoding='unicode')
checks=0
for c in catalog:
 original=c.get('originalSkin',False)
 for sizes in((1,1,1),(.8,1.2,.9),(1.2,.8,1.1)):
  spec=body.prepare(calibrated,c['feet'],table(dict(zip(('body','hands','feet'),sizes))),c['id'],original)
  assert spec.skin is None if original else len(spec.skin.nodes)==74
  for phase,extension in((.01,0),(.25,1),(.5,0),(.75,1),(.99,0)):
   feet={}
   for side,sign in(('L',1),('R',-1)):
    rest=matrix(spec.rest[spec.legs[side].ankle]);rest[:3,3]+=np.array([.025*sign,.08*(phase-.5),.05])
    feet[side]={'ankle':rest.ravel().tolist(),'resting':False}
   _,source=body.pose(spec,phase,table(np.eye(4).ravel().tolist()),None,None,0,None,table(feet),None,None,None,None,None,False,table({'legExtension':extension}))
   if original:
    for side in ('L','R'):
     leg=spec.legs[side]
     np.testing.assert_allclose(np.linalg.solve(matrix(source[leg.ankle]),matrix(source[leg.toe])),matrix(leg.shoeToe),atol=1e-6)
     checks+=1
    continue
   _,world=skin.pose(spec,source)
   for side in('L','R'):
    native_eye=matrix(world[names['eye.'+side]]);source_eye=matrix(source[spec.names['motion.eye.'+side]])
    np.testing.assert_allclose(native_eye[:3,:3],source_eye[:3,:3],atol=1e-5)
    np.testing.assert_allclose(native_eye[:3,3]-matrix(world[names['head']])[:3,3],source_eye[:3,3]-matrix(source[spec.names['motion.head']])[:3,3],atol=1e-6)
    np.testing.assert_allclose(matrix(world[names['shin.'+side]])[:3,3],matrix(source[spec.legs[side].knee])[:3,3],atol=1e-7)
    native=matrix(world[names['foot.'+side]]);control=matrix(source[spec.legs[side].ankle]);contact=np.array([spec.feet[side].position[i]for i in(1,2,3)])
    shoe_contact=json.loads((MOD/c['feet'].lstrip('/')).read_text())['contacts'][side]['position'];shoe_contact=np.array(shoe_contact)*sizes[2]
    np.testing.assert_allclose(native[:3,:3]@shoe_contact+native[:3,3],control[:3,:3]@contact+control[:3,3],atol=1e-6)
    assert np.isfinite(matrix(world[names['forearm_twist.01.'+side]])).all()
    checks+=1
print('PASS:',len(catalog),'character skins;',checks,'foot contacts or toe transforms across steering and independent sizes; Lua modules parse.')
