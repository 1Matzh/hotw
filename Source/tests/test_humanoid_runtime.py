# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Exercise the packaged native adapter, independent sizing and sole contacts."""
import sys,json,numpy as np,xml.etree.ElementTree as E
from pathlib import Path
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
adapter=lua.eval("require('hotw/humanoidSkin')");body=lua.eval("require('hotw/fullBodyRig')");ik=lua.eval("require('hotw/clipIK')")
data=json.loads((MOD/'hotw/humanoid/rig.json').read_text());feet=json.loads((MOD/'hotw/humanoid/feet.json').read_text())['contacts'];count=len(data['nodes'])
assert data['adapter']=='hotw-humanoid'and count==74
calibrated=ik.build(table({side:{'position':[0,0,0],'rotation':[0,0,0]}for side in ('L','R')}));calibrated=calibrated[0]if isinstance(calibrated,tuple)else calibrated
for amounts in ((1,1,1),(.8,1.2,.9),(1.25,.8,1.15)):
 spec=body.prepare(calibrated,'/hotw/humanoid/feet.json',table(dict(zip(('body','hands','feet'),amounts))),'default');factors=adapter.factors(spec)
 assert spec.skin.kind=='hotw-humanoid-v4'and len(factors.nodes)==count
 for phase in(0,.25,.5,.8,1):
  _,source=body.pose(spec,phase,table(np.eye(4).ravel().tolist()),None,None,0);local,world=adapter.pose(spec,source)
  for side in('L','R'):
   old=matrix(source[spec.legs[side].ankle]);new=matrix(world[spec.skin.names['foot.'+side]])
   a=np.array([spec.feet[side].position[i]for i in(1,2,3)]);b=np.array(feet[side]['position'])*amounts[2]
   np.testing.assert_allclose(old[:3,:3]@a+old[:3,3],new[:3,:3]@b+new[:3,3],atol=1e-5)
  for i,node in enumerate(data['nodes']):
   actual=matrix(world[i+1]);assert np.isfinite(actual).all();parent=matrix(world[node['parent']])if node['parent']else np.eye(4)
   np.testing.assert_allclose(parent@matrix(local[i+1]),actual,atol=1e-5)
  if amounts==(1,1,1):
   # A valid hierarchy alone did not catch the former 12 cm head placement
   # error. Compare physical joints directly with the legacy driving pose.
   # Shoulder/elbow positions are solved from the native clavicle and arm
   # lengths; their contact contract is covered by test_humanoid_clavicles.
   for name,role in [('head','head'),('neck','neck'),('shin.L','knee.l'),('shin.R','knee.r')]:
    actual=matrix(world[spec.skin.names[name]])[:3,3];expected=matrix(source[data['sourceSlots'][role]])[:3,3]
    np.testing.assert_allclose(actual,expected,atol=.002,err_msg='Legacy joint alignment: '+name)
 shape=lua.eval("require('hotw/sizeRig')").shape((MOD/'hotw/humanoid/driver.xml').read_text(),factors)
 doc=E.fromstring(shape);ns={'c':'http://www.collada.org/2005/11/COLLADASchema'};skin=doc.find('.//c:skin',ns)
 names=skin.find('c:source/c:Name_array',ns).text.split();a=next(a for a in skin.findall('c:source/c:float_array',ns)if a.get('id').endswith('_binds_array'))
 lookup={node['id']:i+1 for i,node in enumerate(data['nodes'])}
 for name,inverse in zip(names,np.fromstring(a.text,sep=' ').reshape(-1,4,4)):np.testing.assert_allclose(matrix(factors.after[lookup[name]])@inverse,np.eye(4),atol=2e-5)
other=table({'sizes':{'body':1,'hands':1,'feet':1}});assert adapter.prepare(other,'ada')is not None and len(other.skin.nodes)==74
print('PASS: packaged native rig, three independent size combinations, sole contacts, rigid resized binds and shared character adaptation.')
