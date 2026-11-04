# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Inspect native-converted vehicle geometry without changing vehicle assets."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'vendor'))
import json
import numpy as np
from read_cdae import read
from PIL import Image,ImageDraw

folder=Path(__file__).resolve().parents[1]/'experiments/stutter-2026-11/after'
for model in ('jagftype15kene','gtishka','acma45ken'):
    _,doc=read((folder/(model+'.cdae')).read_bytes())
    def array(name,dtype):
        a=doc['vectors'][name]
        return np.frombuffer(a['data'],dtype=dtype).reshape(a['count'],-1)
    nodes=array('nodes','<i4');rots=array('defaultRotations','<i2')/32767;trans=array('defaultTranslations','<f4')
    matrices=[]
    for i,node in enumerate(nodes):
        x,y,z,w=rots[i]/np.linalg.norm(rots[i])
        m=np.eye(4);m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]).T
        m[:3,3]=trans[i];matrices.append(matrices[node[1]]@m if node[1]>=0 else m)
    items=[];groups=[]
    for obj in array('objects','<i4'):
        name=doc['names'][obj[0]];mesh=doc['meshes'][obj[2]]
        if not mesh.get('verts') or not mesh['verts']['count']:continue
        p=np.frombuffer(mesh['verts']['data'],dtype='<f4').reshape(-1,3)
        m=matrices[obj[3]];p=p@m[:3,:3].T+m[:3,3]
        if model=='jagftype15kene'and name=='jagftype15kene_dash':
            # Join UV seams by position, then inspect disconnected interior pieces.
            _,inverse=np.unique(p.round(5),axis=0,return_inverse=True)
            parent=list(range(int(inverse.max())+1))
            def find(i):
                while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
                return i
            ids=np.frombuffer(mesh['indices']['data'],dtype='<u4')
            for a,b,c in ids[:len(ids)//3*3].reshape(-1,3):
                a,b,c=(find(int(inverse[k]))for k in (a,b,c));parent[b]=a;parent[c]=a
            pieces={}
            for i,key in enumerate(inverse):pieces.setdefault(find(int(key)),[]).append(i)
            candidates=[]
            for ids in pieces.values():
                q=p[ids];low=q.min(0);high=q.max(0)
                if len(q)>20 and abs(q.mean(0)[0])<.15 and high[2]>.65 and np.ptp(q,axis=0).max()<.4:
                    candidates.append({'n':len(q),'min':low.round(6).tolist(),'max':high.round(6).tolist(),'center':((low+high)*.5).round(6).tolist()})
            print('JAGUAR COMPONENTS',json.dumps(candidates))
        items.append({'name':name,'count':len(p),'min':p.min(0).round(5).tolist(),'max':p.max(0).round(5).tolist()})
        if model=='jagftype15kene':
            p=p[(abs(p[:,0])<.14)&(p[:,1]>-.4)&(p[:,1]<.15)&(p[:,2]>.6)&(p[:,2]<.85)]
            if len(p):print(model,name,len(p),p.min(0).round(4),p.max(0).round(4))
        elif model=='gtishka':
            if 'shifter'not in name.lower():continue
        else:
            if 'shifter'not in name.lower():continue
        if len(p):
            groups.append((name,p))
            if model!='jagftype15kene':print(model,name,p.min(0),p.max(0))
    image=Image.new('RGB',(1600,1000),'white');draw=ImageDraw.Draw(image)
    colors=['red','blue','green','purple','orange','black','cyan','brown']
    if groups:
        allp=np.concatenate([p for _,p in groups]);lo=allp.min(0);hi=allp.max(0)
        for col,(a,b) in enumerate(((0,1),(1,2))):
            scale=min(700/max(.001,hi[a]-lo[a]),800/max(.001,hi[b]-lo[b]))
            for i,(name,p) in enumerate(groups):
                color=colors[i%len(colors)]
                for point in p:draw.point((int(col*800+50+(point[a]-lo[a])*scale),int(850-(point[b]-lo[b])*scale)),fill=color)
                draw.text((col*800+20,880+i*12),name,fill=color)
            draw.text((col*800+10,10),f'axes {a},{b}; min={lo.round(3)} max={hi.round(3)}',fill='black')
    image.save(folder/(model+'-geometry.png'))
    (folder/(model+'-geometry.json')).write_text(json.dumps(items,indent=2))
    print(model,len(items),'objects')

