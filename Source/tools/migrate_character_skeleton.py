# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Migrate authored skins to the shared HOTW humanoid, retaining source motion."""
from pathlib import Path
from datetime import datetime
from zipfile import ZipFile,ZIP_DEFLATED
import argparse,copy,hashlib,json,re,sys
import xml.etree.ElementTree as E
import numpy as np
ROOT=Path(__file__).resolve().parents[2];MOD=ROOT/'Source/mod';WORK=ROOT/'temp/skeleton-migration';ASSET=ROOT/'Source/assets/hotw_driver'
Q=lambda t:'{http://www.collada.org/2005/11/COLLADASchema}'+t
E.register_namespace('','http://www.collada.org/2005/11/COLLADASchema')
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def nums(v):return ' '.join(format(float(x),'.9g')for x in np.asarray(v).ravel())
def el(p,t,text=None,**attrs):
 n=E.SubElement(p,Q(t),{k:str(v)for k,v in attrs.items()});n.text=text;return n
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def fit_arm_contacts(points,rows,data,source,native):
 """Fit both ends of each community arm to its actual deformation pivots."""
 names={n['name']:i for i,n in enumerate(data['nodes'])};transforms={}
 def frame(axis,hinge):
  y=axis/np.linalg.norm(axis);x=hinge/np.linalg.norm(hinge);z=np.cross(x,y);return np.column_stack([x,y,z])
 for side in('L','R'):
  old=[source[data['sourceSlots'][r+'.'+side.lower()]-1,:3,3]for r in('shoulder','elbow','wrist')]
  new=[native[names[r+'.'+side],:3,3]for r in('upper_arm','forearm','hand')]
  oldaxis=[old[1]-old[0],old[2]-old[1]];newaxis=[new[1]-new[0],new[2]-new[1]]
  oh=np.cross(*oldaxis);nh=np.cross(*newaxis)
  for segment,role in enumerate(('upper_arm','forearm')):
   a,b=oldaxis[segment],newaxis[segment];transform=np.eye(4)
   transform[:3,:3]=frame(b,nh)@np.diag([1,np.linalg.norm(b)/np.linalg.norm(a),1])@frame(a,oh).T
   transform[:3,3]=new[segment]-transform[:3,:3]@old[segment]
   transforms[role+'.'+side]=transform
 matrices=[]
 for row in rows:
  total=0.;value=np.zeros((4,4))
  for j,w in row.items():
   name=data['nodes'][j]['name'];side=name[-1]
   role='upper_arm.'+side if name.startswith('upper_arm.')else'forearm.'+side if name.startswith(('forearm.','forearm_twist.'))else None
   if role in transforms:value+=w*transforms[role];total+=w
  matrices.append(value+(1-total)*np.eye(4))
 matrices=np.array(matrices)
 return np.einsum('nij,nj->ni',matrices,np.column_stack([points,np.ones(len(points))]))[:,:3],matrices
def snapshot():
 WORK.mkdir(parents=True,exist_ok=True);marker=WORK/'snapshot.json'
 if marker.exists():return
 saved=ROOT/'Source/experiments/shared-humanoid-migration/snapshot.json'
 if saved.exists():
  marker.write_bytes(saved.read_bytes());return
 paths=list((MOD/'lua/common/hotw').glob('*.lua'))+list((MOD/'hotw/rigged').glob('*'))
 paths+=list((MOD/'hotw/original').glob('*.json'))+[MOD/'hotw/original/model.xml',MOD/'hotw/characters.json',MOD/'hotw/eyeRig.json']
 for folder in(MOD/'hotw/characters').iterdir():
  if folder.is_dir():paths+=list(folder.glob('*.xml'))+list(folder.glob('*.json'))
 archive=ROOT/'Source/backups'/('skeleton-migration-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.zip');archive.parent.mkdir(exist_ok=True)
 with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=6)as z:
  for p in paths:
   if p.is_file():z.write(p,p.relative_to(ROOT).as_posix())
  for p in(ASSET/'runtime-rig.json',ASSET/'active-review.json'):z.write(p,p.relative_to(ROOT).as_posix())
 dump(marker,{'backup':str(archive),'originalNodes':json.loads((MOD/'hotw/rigged/skeleton.json').read_text())['bones'],'sourceBlend':json.loads((ASSET/'active-review.json').read_text())['blend']})
 print('SNAPSHOT',archive,flush=True)
def original(relative):
 marker=WORK/'snapshot.json'
 if not marker.exists():marker=ROOT/'Source/experiments/shared-humanoid-migration/snapshot.json'
 data=json.loads(marker.read_text(encoding='utf-8'))
 with ZipFile(data['backup'])as z:return z.read('Source/mod/'+relative)
def profile():
 data=json.loads(original('hotw/original/rig.json'));nodes=data['nodes'];names={n['name']:i for i,n in enumerate(nodes)}
 for side in('L','R'):
  fore=np.array(nodes[names['forearm.'+side]]['bind']).reshape(4,4);hand=np.array(nodes[names['hand.'+side]]['bind']).reshape(4,4)
  for j,t in((1,.5),(2,1.)):
   bind=fore.copy();bind[:3,3]=fore[:3,3]*(1-t)+hand[:3,3]*t
   nodes.append({'name':f'forearm_twist.0{j}.{side}','id':'hotw_v4_'+str(len(nodes)),'parent':names['forearm.'+side]+1,'bind':bind.ravel().tolist(),'authoring':f'HOTW_ForearmTwist{j}.{side}','fraction':t})
  shin=np.array(nodes[names['shin.'+side]]['bind']).reshape(4,4);foot=np.array(nodes[names['foot.'+side]]['bind']).reshape(4,4)
  bind=shin.copy();bind[:3,3]=foot[:3,3]
  nodes.append({'name':'shin_endpoint.'+side,'id':'hotw_v4_'+str(len(nodes)),'parent':names['shin.'+side]+1,'bind':bind.ravel().tolist(),'authoring':'HOTW_ShinEndpoint.'+side})
 for side,sign in(('L',1),('R',-1)):
  bind=np.array(nodes[names['head']]['bind']).reshape(4,4);offset=np.eye(4);offset[:3,3]=[sign*.032,-.09,.06];bind=bind@offset
  nodes.append({'name':'eye.'+side,'id':'hotw_v4_'+str(len(nodes)),'parent':names['head']+1,'bind':bind.ravel().tolist(),'authoring':'HOTW_Eye.'+side})
 for i,node in enumerate(nodes):node['id']='hotw_v4_'+str(i)
 data['sourceSlots'].update({'eye.l':56,'eye.r':57})
 data.update(schema=4,name='HOTW shared humanoid',adapter='hotw-humanoid',motionContract='hotw-motion-v1',maxInfluences=8)
 dump(MOD/'hotw/humanoid/rig.json',data);dump(WORK/'profile.json',data)
 print('SHARED PROFILE',len(nodes),'nodes',flush=True)
def lua_pose(data,source):
 sys.path.insert(0,str(ROOT/'Source/tools/vendor'));from lupa.luajit21 import LuaRuntime
 lua=LuaRuntime(unpack_returned_tuples=True)
 def table(v):
  if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
  if isinstance(v,list):return lua.table_from([table(x)for x in v])
  return v
 lua.execute("package.path=.....'/?.lua;'..package.path",str(MOD/'lua/common').replace('\\','/'))
 adapter=lua.eval("require('hotw/humanoidRig')");spec=table({'sizes':{'body':1,'hands':1,'feet':1}});adapter.prepare(spec,table(data));_,world=adapter.pose(spec,table(np.asarray(source).reshape(-1,16).tolist()))
 return np.array([[world[i][j]for j in range(1,17)]for i in range(1,len(data['nodes'])+1)]).reshape(-1,4,4)
def mapping(name):
 simple={'DRIVER:RIG_Center':'pelvis','DRIVER:RIG_Hips':'spine.01','DRIVER:RIG_Cest':'spine.03','DRIVER:RIG_Nek':'neck','DRIVER:RIG_Head':'head'}
 if name in simple:return simple[name]
 for side in('L','R'):
  for a,b in{'Clave':'clavicle','Shoulder':'clavicle','Arm':'upper_arm','ForeArm':'forearm','ForeArm_END':'forearm_twist.02','HAND':'hand','Leg':'thigh','Shin':'shin','Hill':'foot','Foot':'shin_endpoint','Eye':'eye'}.items():
   if name=='DRIVER:RIG_'+a+'_'+side:return b+'.'+side
  for digit in('Thumb','Index','Middle','Ring','Pinkie'):
   for j in range(1,4):
    if name==f'DRIVER:HAND_{side}_Thumb{j}'or name==f'DRIVER:HAND_{digit}{j+(3 if side=="R"else 0)}':return ('pinky'if digit=='Pinkie'else digit.lower())+f'.0{j}.'+side
 raise ValueError('Unmapped source influence '+name)
def split_weights(rows,points,data):
 names={n['name']:i for i,n in enumerate(data['nodes'])};bind=np.array([n['bind']for n in data['nodes']]).reshape(-1,4,4)
 for i,row in enumerate(rows):
  for side in('L','R'):
   for start,end,kind in(('forearm','hand','arm'),('shin','foot','calf')):
    index=names[start+'.'+side];w=row.pop(index,0.)
    if w<=0:continue
    axis=bind[names[end+'.'+side],:3,3]-bind[index,:3,3];t=float(np.clip(np.dot(points[i]-bind[index,:3,3],axis)/np.dot(axis,axis),0,1))
    if kind=='arm':
     # Adjacent roll samples never blend the full wrist twist at one joint.
     amount=t*2;piece=min(1,int(amount));f=amount-piece
     a=index if piece==0 else names['forearm_twist.01.'+side];b=names['forearm_twist.0'+str(piece+1)+'.'+side]
     row[a]=row.get(a,0)+w*(1-f);row[b]=row.get(b,0)+w*f
    else:
     row[index]=row.get(index,0)+w*(1-t);endpoint=names['shin_endpoint.'+side];row[endpoint]=row.get(endpoint,0)+w*t
  ordered=sorted(((j,w)for j,w in row.items()if w>1e-8),key=lambda a:-a[1])[:8];total=sum(w for _,w in ordered);assert total>0
  rows[i]={j:w/total for j,w in ordered}
 return rows
def write_skin(skin,rows,nodes):
 sources={s.get('id'):s for s in skin.findall(Q('source'))};joints=skin.find(Q('joints'))
 js=sources[joints.find(Q('input')+'[@semantic="JOINT"]').get('source')[1:]];a=js.find(Q('Name_array'));a.text=' '.join(n['id']for n in nodes);a.set('count',str(len(nodes)));js.find('.//'+Q('accessor')).set('count',str(len(nodes)))
 ib=sources[joints.find(Q('input')+'[@semantic="INV_BIND_MATRIX"]').get('source')[1:]];a=ib.find(Q('float_array'));a.text=nums(np.linalg.inv(np.array([n['bind']for n in nodes]).reshape(-1,4,4)));a.set('count',str(len(nodes)*16));ib.find('.//'+Q('accessor')).set('count',str(len(nodes)))
 vw=skin.find(Q('vertex_weights'));ws=sources[vw.find(Q('input')+'[@semantic="WEIGHT"]').get('source')[1:]];values=[];pairs=[];counts=[]
 for row in rows:
  entries=sorted(row.items());counts.append(len(entries))
  for j,w in entries:pairs.extend([j,len(values)]);values.append(w)
 a=ws.find(Q('float_array'));a.text=nums(values);a.set('count',str(len(values)));ws.find('.//'+Q('accessor')).set('count',str(len(values)));vw.find(Q('vcount')).text=' '.join(map(str,counts));vw.find(Q('v')).text=' '.join(map(str,pairs))
def replace_skeleton(doc,nodes,old_ids):
 visual=doc.find('.//'+Q('visual_scene'))
 for parent in list(visual.iter(Q('node')))+[visual]:
  for child in list(parent):
   if child.tag==Q('node')and child.get('id')in old_ids:parent.remove(child)
 elements=[];bind=np.array([n['bind']for n in nodes]).reshape(-1,4,4)
 for i,n in enumerate(nodes):
  node=el(elements[n['parent']-1]if n['parent']else visual,'node',id=n['id'],sid=n['id'],name=n['id'],type='JOINT');el(node,'matrix',nums(np.linalg.solve(bind[n['parent']-1],bind[i])if n['parent']else bind[i]),sid='transform');elements.append(node)
 for skeleton in doc.iter(Q('skeleton')):skeleton.text='#'+nodes[0]['id']
def meshes():
 from export_pedal_contacts import arrays
 data=json.loads((WORK/'profile.json').read_text());nodes=data['nodes'];names={n['name']:i for i,n in enumerate(nodes)};newbind=np.array([n['bind']for n in nodes]).reshape(-1,4,4)
 sample=json.loads((ROOT/'Source/animations/Imported_Reference/motion-samples.json').read_text());source=np.array(sample['neutral']).reshape(-1,4,4)
 newpose=lua_pose(data,source.tolist());deform=newpose@np.linalg.inv(newbind);data['neutralPose']=newpose.reshape(-1,16).tolist();dump(MOD/'hotw/humanoid/rig.json',data);dump(WORK/'profile.json',data)
 meta=json.loads(original('hotw/rigged/skeleton.json'));oldids=[n['id']for n in meta['bones']];oldnames=[n['name']for n in meta['bones']]
 catalog=json.loads(original('hotw/characters.json'));current={c['id']:c for c in json.loads((MOD/'hotw/characters.json').read_text())['characters']};reports=[]
 for entry in catalog['characters']:
  cid=entry['id'];relative=entry['model'].lstrip('/');doc=E.fromstring(original(relative));info_path=MOD/entry['meshes'].lstrip('/');info=json.loads(original(entry['meshes'].lstrip('/')));default=cid=='default'
  if default and current[cid]['model'].startswith('/hotw/humanoid/'):
   entry.update(current[cid]);count=json.loads((MOD/entry['meshes'].lstrip('/')).read_text())['sourceVertices'];reports.append({'character':cid,'vertices':count,'neutralSurfaceMaxErrorMetres':0.});continue
  previous_ids=['hotw_v3_'+str(i)for i in range(66)]if default else oldids
  geometry={g.get('id'):g.find(Q('mesh'))for g in doc.findall('.//'+Q('geometry'))};maximum_error=0.;vertices=0
  for skin in doc.findall('.//'+Q('skin')):
   mesh=geometry[skin.get('source')[1:]];values=arrays(mesh);possource=mesh.find(Q('vertices')+'/'+Q('input')+'[@semantic="POSITION"]').get('source')[1:];points=values[possource][:,:3]
   ss={s.get('id'):s for s in skin.findall(Q('source'))};joints=skin.find(Q('joints'));js=ss[joints.find(Q('input')+'[@semantic="JOINT"]').get('source')[1:]].find(Q('Name_array')).text.split();inverse=np.fromstring(ss[joints.find(Q('input')+'[@semantic="INV_BIND_MATRIX"]').get('source')[1:]].find(Q('float_array')).text,sep=' ').reshape(-1,4,4)
   vw=skin.find(Q('vertex_weights'));weights=np.fromstring(ss[vw.find(Q('input')+'[@semantic="WEIGHT"]').get('source')[1:]].find(Q('float_array')).text,sep=' ');counts=np.fromstring(vw.find(Q('vcount')).text,sep=' ',dtype=int);pairs=np.fromstring(vw.find(Q('v')).text,sep=' ',dtype=int).reshape(-1,2)
   rows=[];old_matrices=[];cursor=0
   for count in counts:
    row={};oldmatrix=np.zeros((4,4))
    for j,windex in pairs[cursor:cursor+count]:
     weight=weights[windex];oldindex=previous_ids.index(js[j]);target=oldindex if default else names[mapping(oldnames[oldindex])];row[target]=row.get(target,0)+weight
     oldmatrix+=weight*((newpose[oldindex]if default else source[oldindex])@inverse[j])
    cursor+=count;rows.append(row);old_matrices.append(oldmatrix)
   old_matrices=np.array(old_matrices);hom=np.column_stack([points,np.ones(len(points))]);posed=np.einsum('nij,nj->ni',old_matrices,hom)
   fitted=np.repeat(np.eye(4)[None],len(points),axis=0)
   if not default:
    posed[:,:3],fitted=fit_arm_contacts(posed[:,:3],rows,data,source,newpose)
    # Imported endpoint weights describe the whole forearm, not a wrist-only
    # roll joint. Redistribute them from the elbow before creating roll samples.
    for row in rows:
     for side in('L','R'):
      end=names['forearm_twist.02.'+side];base=names['forearm.'+side]
      if end in row:row[base]=row.get(base,0)+row.pop(end)
   if default:estimated=points.copy()
   else:
    blend=np.array([sum(w*deform[j]for j,w in row.items())for row in rows]);estimated=np.linalg.solve(blend,posed[...,None])[...,0][:,:3]
   rows=split_weights(rows,estimated,data)
   if entry['id']in('dummy_robot','robocop'):
    for row in rows:
     for side in('L','R'):
      base=names['forearm.'+side]
      for suffix in('01','02'):
       j=names['forearm_twist.'+suffix+'.'+side]
       if j in row:row[base]=row.get(base,0)+row.pop(j)
   if default:converted=points.copy();transform=np.repeat(np.eye(4)[None],len(points),axis=0)
   else:
    blend=np.array([sum(w*deform[j]for j,w in row.items())for row in rows]);transform=np.linalg.solve(blend,fitted@old_matrices);converted=np.einsum('nij,nj->ni',transform,hom)[:,:3];rebuilt=np.einsum('nij,nj->ni',blend,np.column_stack([converted,np.ones(len(converted))]));maximum_error=max(maximum_error,float(np.max(np.linalg.norm(rebuilt[:,:3]-posed[:,:3],axis=1))))
   mesh.find(Q('source')+'[@id="'+possource+'"]/'+Q('float_array')).text=nums(converted)
   if not default:
    for ns in mesh.findall(Q('source')):
     accessor=ns.find('.//'+Q('accessor'))
     if ns.get('id')!=possource and any(p.get('name')=='Z'for p in accessor.findall(Q('param')))and int(accessor.get('count'))==len(points):
      normal=np.fromstring(ns.find(Q('float_array')).text,sep=' ').reshape(-1,3);normal=np.einsum('nij,nj->ni',np.linalg.inv(transform[:,:3,:3]).transpose(0,2,1),normal);normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-9);ns.find(Q('float_array')).text=nums(normal)
   write_skin(skin,rows,nodes);vertices+=len(points)
  replace_skeleton(doc,nodes,set(previous_ids));path=MOD/relative;path.parent.mkdir(parents=True,exist_ok=True);E.ElementTree(doc).write(path,encoding='utf-8',xml_declaration=True)
  info.update(schema=4,skeletonProfile='hotw-humanoid-v4',source='Converted community character on the shared HOTW humanoid',boneCount=len(nodes),jointIds=[n['id']for n in nodes],nativeReady=True,rig='/hotw/humanoid/rig.json',migration={'neutralSurfaceMaxErrorMetres':maximum_error,'sourceTopologyPreserved':True,'elbowContactFit':True,'forearmRollSamples':1 if cid in('dummy_robot','robocop')else 3,'calfEndpoints':True})
  dump(info_path,info);entry.update(nativeReady=True,skeleton='hotw-humanoid-v4',rig='/hotw/humanoid/rig.json')
  oldfeet=json.loads(original(entry['feet'].lstrip('/')));contacts=copy.deepcopy(oldfeet['contacts'])
  if not default:
   for side in('L','R'):
    oldfoot=source[oldnames.index('DRIVER:RIG_Hill_'+side)];newfoot=newpose[names['foot.'+side]];rotation=np.linalg.solve(newfoot[:3,:3],oldfoot[:3,:3])
    for key in('position','heel','forward','up'):
     if key in contacts[side]:contacts[side][key]=(rotation@np.array(contacts[side][key])).tolist()
  dump(MOD/entry['feet'].lstrip('/'),{'schema':4,'space':'HOTW foot.L/R local metres','contacts':contacts});reports.append({'character':cid,'vertices':vertices,'neutralSurfaceMaxErrorMetres':maximum_error})
  assert maximum_error<1e-6
  print('MIGRATED',cid,vertices,'vertices, surface error',maximum_error,flush=True)
 dump(MOD/'hotw/characters.json',catalog);dump(WORK/'mesh-validation.json',reports)
 from author_character_bounds import main as author_bounds
 author_bounds()
def motion_name(name):
 simple={'DRIVER:RIG_Center':'center','DRIVER:RIG_Hips':'hips','DRIVER:RIG_Cest':'chest','DRIVER:RIG_Nek':'neck','DRIVER:RIG_Head':'head'}
 if name in simple:return 'motion.'+simple[name]
 for side in('L','R'):
  for a,b in{'Clave':'clavicle','Shoulder':'shoulder','Arm':'upper_arm','ForeArm':'forearm','ForeArm_END':'forearm_end','HAND':'hand','Leg':'thigh','Shin':'shin','Hill':'foot','Foot':'calf_endpoint','Eye':'eye'}.items():
   if name=='DRIVER:RIG_'+a+'_'+side:return 'motion.'+b+'.'+side
 return 'motion.'+mapping(name)
def runtime():
 import shutil
 oldmeta=json.loads(original('hotw/rigged/skeleton.json'));rename={n['name']:motion_name(n['name'])for n in oldmeta['bones']};assert len(set(rename.values()))==57
 dump(WORK/'motion-name-map.json',rename)
 def replace(text):
  for before,after in sorted(rename.items(),key=lambda x:-len(x[0])):text=text.replace(before,after)
  prefixes={'RIG_Center':'center','RIG_Hips':'hips','RIG_Cest':'chest','RIG_Nek':'neck','RIG_Head':'head','RIG_Clave_':'clavicle.','RIG_Shoulder_':'shoulder.','RIG_Arm_':'upper_arm.','RIG_ForeArm_END_':'forearm_end.','RIG_ForeArm_':'forearm.','RIG_HAND_':'hand.','RIG_Leg_':'thigh.','RIG_Shin_':'shin.','RIG_Hill_':'foot.','RIG_Foot_':'calf_endpoint.','RIG_Eye_':'eye.'}
  for before,after in sorted(prefixes.items(),key=lambda x:-len(x[0])):text=text.replace('DRIVER:'+before,'motion.'+after)
  for before,after in sorted(prefixes.items(),key=lambda x:-len(x[0])):text=text.replace(before,('motion.'+after).replace('.','%.'))
  return text.replace('/hotw/rigged/','/hotw/motion/').replace("require('hotw/originalRig')","require('hotw/humanoidSkin')").replace('spec.original','spec.skin')
 for p in(MOD/'lua').rglob('*.lua'):
  if p.name=='originalRig.lua':continue
  text=p.read_text(encoding='utf-8');updated=replace(text)
  if text!=updated:p.write_text(updated,encoding='utf-8')
 target=MOD/'hotw/motion';target.mkdir(exist_ok=True)
 keep=['driver.dae','actor.cs','skeleton.json','grip.json','hand-closure.json','horn.json','idle.json','passengers.json','shift-transition.json','shifts.json','steering.json']
 for filename in keep:
  text=original('hotw/rigged/'+filename).decode('utf-8-sig');text=replace(text).replace('hotw/rigged/','hotw/motion/')
  if filename=='driver.dae':
   doc=E.fromstring(text)
   for tag in('library_geometries','library_controllers','library_materials','library_effects','library_images'):
    element=doc.find(Q(tag))
    if element is not None:doc.remove(element)
   for parent in list(doc.iter()):
    for child in list(parent):
     if child.tag in(Q('instance_controller'),Q('instance_geometry')):parent.remove(child)
   E.ElementTree(doc).write(target/filename,encoding='utf-8',xml_declaration=True)
  else:(target/filename).write_text(text,encoding='utf-8')
 # The default driver now has the same material/shape layout as the catalog.
 current=MOD/'hotw/original';dest=MOD/'hotw/humanoid';catalog=json.loads((MOD/'hotw/characters.json').read_text());entry=catalog['characters'][0];assert entry['id']=='default'
 for old,new in(('model.xml','driver.xml'),('fullbody.json','fullbody.json'),('feet.json','feet.json'),('materials.json','materials.json')):
  text=(current/old).read_text(encoding='utf-8').replace('/hotw/original/','/hotw/humanoid/').replace('hotw_original_','hotw_driver_');(dest/new).write_text(text,encoding='utf-8')
 for field,name in(('model','driver.xml'),('meshes','fullbody.json'),('feet','feet.json'),('materials','materials.json')):entry[field]='/hotw/humanoid/'+name
 dump(MOD/'hotw/characters.json',catalog)
 colors_path=MOD/'hotw/characterColors.json';colors=json.loads(colors_path.read_text())
 for row in colors['characters']['default']:
  for key in('material','map','source'):row[key]=row[key].replace('/hotw/original/','/hotw/humanoid/').replace('hotw_original_','hotw_driver_')
 dump(colors_path,colors)
 required=set()
 for mat in json.loads((dest/'materials.json').read_text()).values():
  for k,v in mat['Stages'][0].items():
   if k.endswith('Map'):required.add(v)
 for row in colors['characters']['default']:required.add(row['source'])
 for path in required:
  relative=path.removeprefix('/hotw/humanoid/');out=dest/relative;out.parent.mkdir(exist_ok=True);shutil.copyfile(current/relative,out)
 print('Runtime migrated: all skins share the humanoid; animation samples retained in motion/',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['snapshot','profile','meshes','runtime']);a=p.parse_args();globals()[a.action]()
