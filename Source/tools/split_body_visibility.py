# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Split prepared character faces at the hips, preserving every skin attribute.

No reimport, retriangulation or skin changes: this is an offline mesh partition.
Can also run after an exporter regenerates a character.
"""
import copy
import json
from pathlib import Path
import xml.etree.ElementTree as E

ROOT=Path(__file__).resolve().parents[1]
NS='http://www.collada.org/2005/11/COLLADASchema'
E.register_namespace('',NS)
def q(name): return '{'+NS+'}'+name

def rename_tree(element, old, new):
    for node in element.iter():
        for attr,value in list(node.attrib.items()):
            if old in value: node.set(attr,value.replace(old,new))

def split(model, metadata):
    doc=E.parse(model);root=doc.getroot()
    report=json.loads(metadata.read_text(encoding='utf-8'))
    skeleton=json.loads((ROOT/'mod/hotw/rigged/skeleton.json').read_text(encoding='utf-8'))
    lower=set();by_id={}
    for b in skeleton['bones']:
        by_id[b['id']]=b
        if any(word in b['name'] for word in ['RIG_Leg_','RIG_Shin_','RIG_Hill_','RIG_Foot_']): lower.add(b['id'])
    geos=root.find(q('library_geometries'));controllers=root.find(q('library_controllers'))
    new_meshes=[];changed=False
    for entry in report['meshes']:
        old=entry['name']
        if not old.startswith('rig_hotw_body'):
            new_meshes.append(entry);continue
        geo=next(x for x in geos if x.get('id')==old)
        controller=next(x for x in controllers if x.find(q('skin')).get('source')=='#'+old)
        skin=controller.find(q('skin'));vw=skin.find(q('vertex_weights'))
        sources={s.get('id'):s for s in skin.findall(q('source'))}
        joint_ref=skin.find(q('joints')+'/'+q('input')+'[@semantic="JOINT"]').get('source')[1:]
        joints=sources[joint_ref].find(q('Name_array')).text.split()
        vi=vw.findall(q('input'));stride=max(int(i.get('offset')) for i in vi)+1
        ji=next(int(i.get('offset')) for i in vi if i.get('semantic')=='JOINT')
        wi=next(int(i.get('offset')) for i in vi if i.get('semantic')=='WEIGHT')
        wr=next(i.get('source')[1:] for i in vi if i.get('semantic')=='WEIGHT')
        weights=list(map(float,sources[wr].find(q('float_array')).text.split()))
        counts=list(map(int,vw.find(q('vcount')).text.split()));values=list(map(int,vw.find(q('v')).text.split()))
        spans=[];scores=[];cursor=0
        for count in counts:
            chunk=values[cursor:cursor+stride*count];cursor+=stride*count;spans.append(chunk)
            scores.append(sum(weights[chunk[o+wi]] for o in range(0,len(chunk),stride) if joints[chunk[o+ji]] in lower))
        mesh=geo.find(q('mesh'));tri=mesh.find(q('triangles'))
        inputs=tri.findall(q('input'));ts=max(int(i.get('offset')) for i in inputs)+1
        vertex_offset=next(int(i.get('offset')) for i in inputs if i.get('semantic')=='VERTEX')
        indices=list(map(int,tri.find(q('p')).text.split()))
        parts={'upperbody':[],'lowerbody':[]}
        for start in range(0,len(indices),ts*3):
            face=indices[start:start+ts*3]
            part='lowerbody' if sum(scores[face[k+vertex_offset]] for k in range(0,ts*3,ts))/3>=.5 else 'upperbody'
            parts[part].extend(face)
        # All prepared sources use aligned position/normal/UV vertex indices.
        for n in range(0,len(indices),ts): assert len(set(indices[n:n+ts]))==1
        nodes=root.find(q('library_visual_scenes')).iter(q('node'))
        instance_node=next(n for n in nodes if n.find(q('instance_controller')) is not None and n.find(q('instance_controller')).get('url')=='#'+controller.get('id'))
        parent=next(p for p in root.iter() if instance_node in list(p))
        for part,faces in parts.items():
            if not faces:continue
            name=old.replace('rig_hotw_body','rig_hotw_'+part,1)
            used=sorted(set(faces));remap={v:i for i,v in enumerate(used)}
            g=copy.deepcopy(geo);c=copy.deepcopy(controller);node=copy.deepcopy(instance_node)
            gm=g.find(q('mesh'))
            for source in gm.findall(q('source')):
                array=source.find(q('float_array'));acc=source.find(q('technique_common')+'/'+q('accessor'))
                width=int(acc.get('stride'));raw=array.text.split()
                assert int(acc.get('count'))==len(counts)
                compact=[v for i in used for v in raw[i*width:(i+1)*width]]
                array.text=' '.join(compact);array.set('count',str(len(compact)));acc.set('count',str(len(used)))
            t=gm.find(q('triangles'));t.set('count',str(len(faces)//(ts*3)));t.find(q('p')).text=' '.join(str(remap[i]) for i in faces)
            cv=c.find(q('skin')+'/'+q('vertex_weights'));cv.set('count',str(len(used)))
            cv.find(q('vcount')).text=' '.join(str(counts[i]) for i in used)
            cv.find(q('v')).text=' '.join(str(v) for i in used for v in spans[i])
            for element in [g,c,node]:rename_tree(element,old,name)
            geos.append(g);controllers.append(c);parent.append(node)
            new_meshes.append({**entry,'name':name,'part':part,'vertices':len(used),'triangles':len(faces)//(ts*3)})
        geos.remove(geo);controllers.remove(controller);parent.remove(instance_node);changed=True
    if changed:
        assert sum(x['triangles'] for x in new_meshes)==sum(x['triangles'] for x in report['meshes'])
        report['meshes']=new_meshes
        doc.write(model,encoding='utf-8',xml_declaration=True)
        metadata.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return changed

if __name__=='__main__':
    catalog=json.loads((ROOT/'mod/hotw/characters.json').read_text())
    for c in catalog['characters']:
        changed=split(ROOT/'mod'/c['model'].lstrip('/'),ROOT/'mod'/c['meshes'].lstrip('/'))
        print(c['id'], 'partitioned' if changed else 'already partitioned',flush=True)
