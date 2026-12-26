# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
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

def size_skin(character, original, sizes):
 spec=body.prepare(calibrated,character['feet'],table(dict(zip(('body','hands','feet'),sizes))),character['id'],True)
 factors=spec.sizeFactors
 scaled=E.fromstring(body.shape(character['model'],True,factors))
 skin_joints={node['id']:i for i,node in enumerate(spec.nodes.values(),1)}
 before_bind={name:matrix(factors.before[i])[:3,3]for name,i in skin_joints.items()}
 after_bind={name:matrix(factors.after[i])[:3,3]for name,i in skin_joints.items()}

 def array(parent,suffix):
  return next(a for a in parent.iter(Q('float_array'))if a.get('id').endswith(suffix))

 def geometry(doc):
  return {g.get('id'):g for g in doc.iter(Q('geometry'))}

 before_geometry,after_geometry=geometry(original),geometry(scaled)
 for original_skin,scaled_skin in zip(original.iter(Q('skin')),scaled.iter(Q('skin')),strict=True):
  mesh=original_skin.get('source')[1:];context=f"{character['id']} {mesh} {sizes}"
  points=np.fromstring(array(before_geometry[mesh],'_pos_array').text,sep=' ').reshape(-1,3)
  actual=np.fromstring(array(after_geometry[mesh],'_pos_array').text,sep=' ').reshape(-1,3)
  joints=original_skin.find('.//'+Q('Name_array')).text.split()
  counts=np.fromstring(original_skin.find('.//'+Q('vcount')).text,sep=' ',dtype=int)
  pairs=np.fromstring(original_skin.find('.//'+Q('v')).text,sep=' ',dtype=int).reshape(-1,2)
  vertex_ids=np.repeat(np.arange(len(points)),counts)
  weights=np.fromstring(array(original_skin,'_weights_array').text,sep=' ')[pairs[:,1]]
  amount=np.array([factors[name] for name in joints])
  offsets=np.array([after_bind[name]-factors[name]*before_bind[name] for name in joints])
  expected=np.zeros_like(points)
  np.add.at(expected,vertex_ids,(points[vertex_ids]*amount[pairs[:,0],None]+offsets[pairs[:,0]])*weights[:,None])
  totals=np.bincount(vertex_ids,weights,minlength=len(points))
  np.divide(expected,totals[:,None],out=expected,where=totals[:,None]>0)
  expected[totals==0]=points[totals==0]
  np.testing.assert_allclose(actual,expected,atol=2e-8,err_msg=context)
  np.testing.assert_array_equal(array(scaled_skin,'_weights_array').text,array(original_skin,'_weights_array').text)

  old_inverse=np.fromstring(array(original_skin,'_binds_array').text,sep=' ').reshape(-1,4,4)
  new_inverse=np.fromstring(array(scaled_skin,'_binds_array').text,sep=' ').reshape(-1,4,4)
  old_pivots=np.column_stack([[before_bind[name] for name in joints],np.ones(len(joints))])
  new_pivots=np.column_stack([[after_bind[name] for name in joints],np.ones(len(joints))])
  # A legacy skin's authored local offset can be nonzero even at the joint.
  np.testing.assert_allclose(np.einsum('nij,nj->ni',new_inverse[:,:3],new_pivots),
                             np.einsum('nij,nj->ni',old_inverse[:,:3],old_pivots)*amount[:,None],
                             atol=2e-8,err_msg=context)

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
 if original:
  size_skin(c,doc,(.9,.9,.9))
  if c['id'] in ('ada','brian','dummy_robot','james_bond'):
   size_skin(c,doc,(.7,.8,1.15))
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
