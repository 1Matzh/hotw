# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
import sys,json,xml.etree.ElementTree as E
import numpy as np
root=Path.cwd()/'Source';sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
 if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
 if isinstance(v,list):return lua.table_from([table(x)for x in v])
 return v
lua.execute("package.path=.....'/?.lua;'..package.path",(root/'mod/lua/common').as_posix())
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
rig=lua.eval("require('hotw/fullBodyRig')");source=(root/'mod/hotw/rigged/driver.dae').read_text();spec=rig.prepare(source)
lua.execute('''
local m=require('hotw/clipIK').rigMath
function share(spec,out,amount)
 for _,side in ipairs({'L','R'})do
  local u=spec.names['DRIVER:RIG_Arm_'..side];local f=spec.names['DRIVER:RIG_ForeArm_'..side]
  local reference=m.mul(m.inverse(m.rot(spec.bind[f])),m.rot(spec.bind[u]))
  local desired=m.mul(m.rot(out[f]),reference)
  local axis=m.apply(m.inverse(m.rot(spec.bind[u])),m.sub(m.pos(spec.bind[f]),m.pos(spec.bind[u])))
  desired=m.mul(m.between(m.apply(desired,axis),m.sub(m.pos(out[f]),m.pos(out[u]))),desired)
  local a=m.rot(out[u]);local b=desired;local pair=m.matrix(a,m.pos(out[u]));local endPose=m.matrix(b,m.pos(out[u]));for n=1,16 do pair[n+16]=endPose[n]end
  local trace=m.mul(desired,m.inverse(a));local angle=math.acos(math.max(-1,math.min(1,(trace[1]+trace[5]+trace[9]-1)*.5)))
  local weight=amount==2 and math.min(.5,math.rad(30)/math.max(1e-9,angle))or amount==3 and 1 or amount
  local old=m.rot(out[u]);out[u]=m.sample({pair},1,2,weight)
  if amount==3 then
   local joint=spec.names['DRIVER:RIG_Shoulder_'..side];local oldShoulder=out[joint];local root=m.pos(out[u]);local delta=m.mul(m.rot(out[u]),m.inverse(old))
   out[joint]=m.matrix(m.mul(delta,m.rot(oldShoulder)),m.add(root,m.apply(delta,m.sub(m.pos(oldShoulder),root))))
  end
 end
 return out
end
''')
def mat(v):return np.array([v[i]for i in range(1,17)]).reshape(4,4)
meta=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text());ids={b['id']:i for i,b in enumerate(meta['bones'])}
doc=E.parse(root/'mod/hotw/rigged/fullbody.dae');ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
meshes={}
for side in ('L','R'):
 skin=doc.find('.//c:skin[@source="#rig_hotw_sleeves_'+side+'0"]',ns)
 sources={s.attrib['id']:s for s in skin.findall('c:source',ns)}
 def sourceFor(element,semantic):return sources[element.find('c:input[@semantic="'+semantic+'"]',ns).attrib['source'][1:]]
 joints=skin.find('c:joints',ns);names=sourceFor(joints,'JOINT').find('c:Name_array',ns).text.split()
 binds=np.fromstring(sourceFor(joints,'INV_BIND_MATRIX').find('c:float_array',ns).text,sep=' ').reshape(-1,4,4);binds[:,:3,:]*=float(spec.scale)
 weights=skin.find('c:vertex_weights',ns);values=np.fromstring(sourceFor(weights,'WEIGHT').find('c:float_array',ns).text,sep=' ')
 counts=np.fromstring(weights.find('c:vcount',ns).text,sep=' ',dtype=int);stride=len(weights.findall('c:input',ns));pairs=np.fromstring(weights.find('c:v',ns).text,sep=' ',dtype=int).reshape(-1,stride)
 ji=int(weights.find('c:input[@semantic="JOINT"]',ns).attrib['offset']);wi=int(weights.find('c:input[@semantic="WEIGHT"]',ns).attrib['offset'])
 W=np.zeros((len(counts),len(names)));offset=0
 for i,n in enumerate(counts):
  for row in pairs[offset:offset+n]:W[i,row[ji]]+=values[row[wi]]
  offset+=n
 u=spec.names['DRIVER:RIG_Arm_'+side]-1;f=spec.names['DRIVER:RIG_ForeArm_'+side]-1
 U=names.index(meta['bones'][u]['id']);F=names.index(meta['bones'][f]['id'])
 elbow=(W[:,U]>.05)&(W[:,F]>.05)
 shoulder=(W[:,U]>.05)&(W[:,U]<.95)&(W[:,F]<.05)
 meshes[side]=(W,binds,[ids[n]for n in names],elbow,shoulder)
report={};examples={}
identity=table(np.eye(4).ravel().tolist())
for amount in (0,.5,1,2,3):
 result={s:{'elbow':[],'shoulder':[]}for s in ('L','R')}
 for phase in (.1,.3,.495,.7,.9):
  for width in (-.12,0,.15):
   raw=rig.pose(spec,phase,identity,None,None,0,width)[1];out=lua.globals().share(spec,raw,amount)
   pose=np.array([mat(out[i])for i in range(1,len(spec.nodes)+1)])
   if phase==.495 and width==0:examples[str(amount)]=[p.ravel().tolist()for p in pose]
   for side,(W,binds,order,elbow,shoulder)in meshes.items():
    transform=np.einsum('vb,bij->vij',W,(pose[order]@binds)[:,:3,:3]);scales=np.linalg.svd(transform,compute_uv=False)[:,-1]
    for key,mask in (('elbow',elbow),('shoulder',shoulder)):result[side][key].extend(scales[mask].tolist())
 report[str(amount)]={s:{k:{'min':min(v),'p10':float(np.quantile(v,.1)),'count':len(v)}for k,v in r.items()}for s,r in result.items()}
print(json.dumps(report,indent=2))
(root/'experiments/elbow-twist/probe.json').write_text(json.dumps(report,indent=2))
(root/'experiments/elbow-twist/preview-poses.json').write_text(json.dumps({'bones':meta['bones'],'poses':examples}))
