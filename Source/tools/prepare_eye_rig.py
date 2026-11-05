# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Append a shared rotation-only eye pair and prepare per-character eye weights."""
from pathlib import Path
import copy,json,math
import numpy as np
import xml.etree.ElementTree as E
ROOT=Path(__file__).resolve().parents[1]
MOD=ROOT/'mod'
Q=lambda s:'{http://www.collada.org/2005/11/COLLADASchema}'+s
E.register_namespace('','http://www.collada.org/2005/11/COLLADASchema')
EYES={'L':('joint_55','DRIVER:RIG_Eye_L'),'R':('joint_56','DRIVER:RIG_Eye_R')}
MATERIAL={'ada':7,'brian':2,'james_bond':2,'rinoa':5}
DEFAULT={'L':[.032,-.09,.06],'R':[-.032,-.09,.06]}
def numbers(a):return ' '.join(f'{v:.9g}'for v in np.asarray(a).ravel())
def el(parent,tag,text=None,**attrs):
    node=E.SubElement(parent,Q(tag),attrs)
    if text is not None:node.text=str(text)
    return node
def source(parent,name,a,stride,params,kind='float'):
    node=el(parent,'source',id=name);flat=list(a)if kind=='Name'else np.asarray(a).ravel()
    el(node,kind+'_array',' '.join(flat)if kind=='Name'else numbers(flat),id=name+'_array',count=str(len(flat)))
    acc=el(el(node,'technique_common'),'accessor',source='#'+name+'_array',count=str(len(flat)//stride),stride=str(stride))
    for p in params:el(acc,'param',name=p,type='Name'if kind=='Name'else'float4x4'if stride==16 else'float')
def globals_of(doc):
    out={}
    def walk(node,parent):
        a=node.find(Q('matrix'));a=np.fromstring(a.text,sep=' ').reshape(4,4)if a is not None else np.eye(4)
        world=parent@a
        if node.get('id'):out[node.get('id')]=world
        for child in node.findall(Q('node')):walk(child,world)
    for node in doc.find('.//'+Q('visual_scene')).findall(Q('node')):walk(node,np.eye(4))
    return out

def skeleton_nodes(doc,positions,native):
    world=globals_of(doc);scale=1 if native else np.linalg.norm(world['joint_4'][:3,0])
    head=next(n for n in doc.iter(Q('node'))if n.get('id')=='joint_4')
    for side,(id,name)in EYES.items():
        node=next((n for n in doc.iter(Q('node'))if n.get('id')==id),None)
        if node is None:node=el(head,'node',id=id,sid=id,name=id,type='JOINT');el(node,'matrix',sid='transform')
        local=np.eye(4);local[:3,3]=np.asarray(positions[side])/scale
        node.find(Q('matrix')).text=numbers(local)
    return scale

def ensure_shared():
    path=MOD/'hotw/rigged/driver.dae';tree=E.parse(path);doc=tree.getroot()
    skeleton_nodes(doc,DEFAULT,False)
    ids={n.get('id'):n for n in doc.iter()if n.get('id')}
    animations=doc.find(Q('library_animations'));clip=doc.find('.//'+Q('animation_clip'))
    for side,(id,name)in EYES.items():
        if id+'_anim_pose_array'in ids:continue
        template=copy.deepcopy(doc.find('.//'+Q('animation')+'[@id="joint_4_anim"]'))
        text=E.tostring(template,encoding='unicode').replace('joint_4_anim',id+'_anim').replace('joint_4/transform',id+'/transform')
        anim=E.fromstring(text);pose=anim.find('.//'+Q('float_array')+'[@id="'+id+'_anim_pose_array"]')
        frames=int(pose.get('count'))//16
        mat=next(n for n in doc.iter(Q('node'))if n.get('id')==id).find(Q('matrix')).text
        pose.text=' '.join([mat]*frames);animations.append(anim)
        el(clip,'instance_animation',url='#'+id+'_anim')
    head=globals_of(doc)['joint_4'];scale=np.linalg.norm(head[:3,0])
    reweight(doc,doc.find('.//'+Q('geometry')),{},head,{side:(np.asarray(pos)/scale).tolist()for side,pos in DEFAULT.items()})
    tree.write(path,encoding='utf-8',xml_declaration=True)
    meta_path=MOD/'hotw/rigged/skeleton.json';meta=json.loads(meta_path.read_text(encoding='utf-8'))
    old=meta['bones'][:55];assert [b['id']for b in old]==['joint_'+str(i)for i in range(55)]
    meta['bones']=old+[{'id':id,'name':name,'parent':5}for id,name in EYES.values()]
    meta_path.write_text(json.dumps(meta,separators=(',',':'))+'\n',encoding='utf-8')

def mesh_data(mesh):
    arrays={s.get('id'):np.fromstring(s.find(Q('float_array')).text,sep=' ').reshape(-1,int(s.find('.//'+Q('accessor')).get('stride')))for s in mesh.findall(Q('source'))}
    tri=mesh.find(Q('triangles'));inputs=tri.findall(Q('input'));stride=max(int(x.get('offset'))for x in inputs)+1
    indices=np.fromstring(tri.find(Q('p')).text,sep=' ',dtype=int).reshape(-1,3,stride)
    pos=arrays[mesh.find(Q('vertices')+'/'+Q('input')).get('source')[1:]]
    uvinput=next(x for x in inputs if x.get('semantic')=='TEXCOORD')
    return pos,arrays[uvinput.get('source')[1:]],indices,tri

def fit_center(p):
    mean=p.mean(0);span=np.ptp(p,axis=0)
    a=2*(p-mean);rhs=np.sum((p-mean)**2,axis=1)
    solution,_,rank,_=np.linalg.lstsq(np.column_stack([a,np.ones(len(p))]),rhs,rcond=None)
    center=mean+solution[:3];radius=math.sqrt(max(0,solution[3]+solution[:3]@solution[:3]))
    if rank==4 and .008<radius<.028 and np.linalg.norm(center-mean)<.025:return center
    center=(p.min(0)+p.max(0))*.5
    center[1]=p[:,1].min()+max(.01,span[0]*.55)
    return center

def reweight(doc,geo,vertex_sides,head,positions):
    controller=next(c for c in doc.findall('.//'+Q('controller'))if c.find(Q('skin')).get('source')=='#'+geo.get('id'))
    skin=controller.find(Q('skin'));sources={s.get('id'):s for s in skin.findall(Q('source'))}
    joints=skin.find(Q('joints'));refs={n.get('semantic'):n.get('source')[1:]for n in joints}
    joint_source=sources[refs['JOINT']];names=joint_source.find(Q('Name_array')).text.split()
    bind_source=sources[refs['INV_BIND_MATRIX']];binds=np.fromstring(bind_source.find(Q('float_array')).text,sep=' ').reshape(-1,4,4).tolist()
    indices={}
    for side,(id,_)in EYES.items():
        eye=np.eye(4);eye[:3,3]=positions[side];inverse=np.linalg.inv(head@eye).tolist()
        if id in names:j=names.index(id);binds[j]=inverse
        else:j=len(names);names.append(id);binds.append(inverse)
        indices[side]=j
    joint_source.find(Q('Name_array')).text=' '.join(names);joint_source.find(Q('Name_array')).set('count',str(len(names)));joint_source.find('.//'+Q('accessor')).set('count',str(len(names)))
    bind_source.find(Q('float_array')).text=numbers(binds);bind_source.find(Q('float_array')).set('count',str(len(names)*16));bind_source.find('.//'+Q('accessor')).set('count',str(len(names)))
    vw=skin.find(Q('vertex_weights'));wref=next(n.get('source')[1:]for n in vw if n.tag==Q('input')and n.get('semantic')=='WEIGHT')
    ws=sources[wref];weights=np.fromstring(ws.find(Q('float_array')).text,sep=' ').tolist()
    try:one=weights.index(1.)
    except ValueError:one=len(weights);weights.append(1.)
    counts=np.fromstring(vw.find(Q('vcount')).text,sep=' ',dtype=int);pairs=np.fromstring(vw.find(Q('v')).text,sep=' ',dtype=int).reshape(-1,2)
    cursor=0;new=[];newcounts=[]
    for i,count in enumerate(counts):
        if i in vertex_sides:new.extend([indices[vertex_sides[i]],one]);newcounts.append(1)
        else:new.extend(pairs[cursor:cursor+count].ravel().tolist());newcounts.append(int(count))
        cursor+=count
    vw.find(Q('vcount')).text=' '.join(map(str,newcounts));vw.find(Q('v')).text=' '.join(map(str,new))
    ws.find(Q('float_array')).text=numbers(weights);ws.find(Q('float_array')).set('count',str(len(weights)));ws.find('.//'+Q('accessor')).set('count',str(len(weights)))

def prepare_character(cid):
    catalog=json.loads((MOD/'hotw/characters.json').read_text(encoding='utf-8'))['characters'];char=next(c for c in catalog if c['id']==cid)
    path=MOD/char['model'].lstrip('/');tree=E.parse(path);doc=tree.getroot();native=char.get('nativeReady',False)
    world=globals_of(doc);head=world['joint_4'].copy();head[:3,:3]/=np.linalg.norm(head[:3,0])
    positions=copy.deepcopy(DEFAULT);profile={'enabled':False,'eyes':{s:{'position':p}for s,p in positions.items()}}
    report_path=MOD/char['meshes'].lstrip('/');report=json.loads(report_path.read_text(encoding='utf-8'))
    if cid in MATERIAL:
        points=[];targets=[]
        for geo in doc.findall('.//'+Q('geometry')):
            me=geo.find(Q('mesh'));tr=me.find(Q('triangles'))
            if tr.get('material')!='hotw_character_'+cid+'_'+str(MATERIAL[cid]):continue
            p,_,_,_=mesh_data(me);local=(np.linalg.inv(head)@np.column_stack([p,np.ones(len(p))]).T).T[:,:3]
            sides={i:'L'if v[0]>0 else'R'for i,v in enumerate(local)}
            points.extend(local);targets.append((geo,sides))
        points=np.asarray(points);assert len(points)>8
        positions={side:fit_center(points[points[:,0]>0 if side=='L'else points[:,0]<0]).tolist()for side in EYES}
        for geo,sides in targets:reweight(doc,geo,sides,head,positions)
        profile={'enabled':True,'eyes':{s:{'position':p}for s,p in positions.items()}}
    scale=skeleton_nodes(doc,positions,native)
    if not profile['enabled']:
        actual_head=globals_of(doc)['joint_4']
        reweight(doc,doc.find('.//'+Q('geometry')),{},actual_head,{side:(np.asarray(p)/scale).tolist()for side,p in positions.items()})
    tree.write(path,encoding='utf-8',xml_declaration=True);report['eyeBones']=2
    report_path.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    profile_path=MOD/'hotw/eyeRig.json';profiles=json.loads(profile_path.read_text(encoding='utf-8'))if profile_path.exists()else{'schema':1,'characters':{}}
    profiles['characters'][cid]=profile;profile_path.write_text(json.dumps(profiles,indent=2)+'\n',encoding='utf-8')
    return profile

def main():
    ensure_shared()
    for char in json.loads((MOD/'hotw/characters.json').read_text(encoding='utf-8'))['characters']:
        profile=prepare_character(char['id']);print(char['id'],'active eyes'if profile['enabled']else'empty eye bones',flush=True)
if __name__=='__main__':main()
