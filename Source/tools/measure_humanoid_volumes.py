# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Compare actual surface sections, independent of mesh vertex density."""
import json,hashlib,argparse
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input',type=Path,required=True,help='A length-fitted, unthickened comparison snapshot')
parser.add_argument('--output',type=Path,default=ROOT/'temp/playermod-driver/volume-measurements.json')
args=parser.parse_args();path=args.input;data=json.loads(path.read_text())
profile=json.loads((ROOT/'Source/assets/hotw_driver/runtime-rig.json').read_text())
source=np.array(data['sourcePose']).reshape(-1,4,4);native=np.array(data['nativePose']).reshape(-1,4,4)
names={n['name']:i for i,n in enumerate(profile['nodes'])}
def unit(v):return v/np.linalg.norm(v)
def rows(label,part):return [r for r in data[label]if part(r['name'])]
def section(meshes,origin,basis,radius=.26):
 points=[]
 for row in meshes:
  p=(np.array(row['positions'])-origin)@basis;t=np.array(row['triangles'])
  for a,b in ((0,1),(1,2),(2,0)):
   x,y=p[t[:,a]],p[t[:,b]];mask=x[:,1]*y[:,1]<0;x,y=x[mask],y[mask]
   q=x+(y-x)*(x[:,1]/(x[:,1]-y[:,1]))[:,None]
   points.extend(q[np.linalg.norm(q[:,[0,2]],axis=1)<radius])
 p=np.array(points);assert len(p)>5,([r['name']for r in meshes],origin.tolist(),len(p))
 return np.quantile(p,.99,axis=0)[[0,2]]-np.quantile(p,.01,axis=0)[[0,2]]
report={'inputSha256':hashlib.sha256(path.read_bytes()).hexdigest(),'method':'triangle-plane intersections; median of three limb sections','limbs':{},'torso':{},'hands':{}}
for s in ('L','R'):
 for part,a,b,ra,rb in [('arm','upper_arm','forearm','shoulder','elbow'),('arm','forearm','hand','elbow','wrist'),('leg','thigh','shin','hip','knee'),('leg','shin','foot','knee','ankle')]:
  start=source[profile['sourceSlots'][ra+'.'+s.lower()]-1,:3,3];end=source[profile['sourceSlots'][rb+'.'+s.lower()]-1,:3,3]
  y=unit(end-start);x=unit(np.cross(y,[0,1,0]));z=np.cross(x,y);basis=np.column_stack((x,y,z));spans={}
  for label in ('legacy','original'):
   meshes=rows(label,lambda n:('sleeves_'+s in n or'gloves_'+s in n)if part=='arm'else'lowerbody'in n)
   spans[label]=np.median([section(meshes,start+(end-start)*at,basis,.14)for at in(.3,.5,.7)],axis=0)
  # Preserve left/right symmetry below, while retaining measured anisotropy.
  bind=np.array(profile['nodes'][names[a+'.'+s]]['bind']).reshape(4,4);skin=native[names[a+'.'+s],:3,:3]@bind[:3,:3].T
  report['limbs'][a+'.'+s]={'ratio':(spans['legacy']/spans['original']).tolist(),'restBasis':(skin.T@basis).tolist(),'legacy':spans['legacy'].tolist(),'native':spans['original'].tolist()}
 for label in ('legacy','original'):
  meshes=rows(label,lambda n:'gloves_'+s in n);points=np.concatenate([r['positions']for r in meshes]);frame=np.array(profile['calibration'][s.lower()]['palmReference']).reshape(3,3)
  o=source[profile['sourceSlots']['wrist.'+s.lower()]-1,:3,3];q=(points-o)@frame;length=np.linalg.norm(profile['calibration'][s.lower()]['sourceKnuckle']);q=q[(q[:,1]>.25*length)&(q[:,1]<.8*length)]
  report['hands'].setdefault(s,{})[label]=(np.quantile(q,.98,axis=0)-np.quantile(q,.02,axis=0))[[0,2]].tolist()
 report['hands'][s]['ratio']=(np.array(report['hands'][s]['legacy'])/report['hands'][s]['original']).tolist()
 # Feet are fitted from the complete rest-boot surface in the fitter. A
 # foot-weight threshold alone excludes heel vertices blended with the shin.
for n in('pelvis','spine.01','spine.02','spine.03'):
 pose=native[names[n]];y=unit(pose[:3,1]);x=np.array([1.,0,0]);z=unit(np.cross(x,y));y=np.cross(z,x);basis=np.column_stack((x,y,z));spans={}
 for label in('legacy','original'):
  meshes=rows(label,lambda n:('upperbody'in n or'lowerbody'in n or'sleeves_'in n)and'shoes'not in n)if label=='legacy'else rows(label,lambda n:'body_original_body'in n or'sleeves_'in n)
  spans[label]=section(meshes,pose[:3,3],basis)
 report['torso'][n]={'ratio':(spans['legacy']/spans['original']).tolist(),'legacy':spans['legacy'].tolist(),'native':spans['original'].tolist()}
args.output.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
