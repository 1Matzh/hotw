# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Calibrate HOTW motion against the supplied native humanoid bind skeleton."""
import bpy,json,sys,re
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver'
sys.path.insert(0,str(Path(__file__).parent));from retarget_original_driver import frame
def flat(m):return [x for row in m for x in row]
def semantic(name):
 n=name.split('_',1)[1]
 basic={'Hips':'pelvis','Spine':'spine.01','Spine1':'spine.02','Spine2':'spine.03','Neck':'neck','Head':'head','HeadTop_End':'head.end'}
 if n in basic:return basic[n]
 side='L'if n.startswith('Left')else'R';n=n[4:]if side=='L'else n[5:]
 limbs={'Shoulder':'clavicle','Arm':'upper_arm','ForeArm':'forearm','Hand':'hand','UpLeg':'thigh','Leg':'shin','Foot':'foot','ToeBase':'toe','Toe_End':'toe.end'}
 if n in limbs:return limbs[n]+'.'+side
 d=re.fullmatch('Hand(Thumb|Index|Middle|Ring|Pinky)([1-4])',n)
 assert d,name
 return d[1].lower()+'.%02d.'%int(d[2])+side
def run():
 bpy.ops.wm.open_mainfile(filepath=str(ASSET/'driver-hotw.blend'),load_ui=False,use_scripts=False)
 rig=bpy.data.objects['HOTW_Driver_Rig'];rest={semantic(b.name):b.matrix_local.copy()for b in rig.data.bones}
 fitted=json.loads((ASSET/'proportions.json').read_text())if bpy.data.objects['HOTW_Driver'].get('HOTW_proportion_fit_version')else None
 nodes=[{'id':'hotw_v3_0','name':'root','parent':0,'bind':flat(Matrix.Identity(4)),'authoring':None}]
 for b in rig.data.bones:
  parent=next(i for i,n in enumerate(nodes)if n['name']==semantic(b.parent.name))if b.parent else 0
  nodes.append({'id':'hotw_v3_'+str(len(nodes)),'name':semantic(b.name),'parent':parent+1,'bind':flat(b.matrix_local),'authoring':b.name})
 source=json.loads((ROOT/'temp/driver-rig/animation-samples.json').read_text());names=source['sourceBoneNames']
 def matrices(rows):return {n:Matrix([r[i:i+4]for i in range(0,16,4)])for n,r in zip(names,rows)}
 neutral=matrices(source['neutral']);bind=matrices(source['bind'])
 def src(p,n):return p['DRIVER:RIG_'+n].translation
 def digit(d,i,s):return 'DRIVER:HAND_'+s+'_Thumb'+str(i)if d=='thumb'else'DRIVER:HAND_'+('Pinkie'if d=='pinky'else d.title())+str(i if s=='L'else i+3)
 def palm(p,s):
  w=src(p,'HAND_'+s);kn=[p[digit(d,1,s)].translation for d in ('index','middle','ring','pinky')];f=sum(kn,Vector())/4-w;n=f.cross(kn[-1]-kn[0])*(1 if s=='L'else-1);return frame(f,n),n.normalized()
 slots={k:names.index('DRIVER:RIG_'+n)+1 for k,n in [('center','Center'),('hips','Hips'),('chest','Cest'),('neck','Nek'),('head','Head')]}
 calibration={};limb_offsets={};native={n:rest[n].translation for n in rest}
 for s in ('L','R'):
  for role,old in [('shoulder','Arm'),('elbow','ForeArm'),('wrist','HAND'),('hip','Leg'),('knee','Shin'),('ankle','Hill')]:slots[role+'.'+s.lower()]=names.index('DRIVER:RIG_'+old+'_'+s)+1
  hand=rest['hand.'+s];kn=[native[d+'.01.'+s]for d in ('index','middle','ring','pinky')];f=sum(kn,Vector())/4-hand.translation;n=f.cross(kn[-1]-kn[0])*(1 if s=='L'else-1)
  source_hand=neutral['DRIVER:RIG_HAND_'+s];palm_ref,_=palm(neutral,s)
  c={'palmReference':flat(palm_ref.to_matrix()),'handOffset':flat((frame(f,n).inverted()@hand.to_quaternion()).to_matrix()),'knuckleVector':list(hand.to_quaternion().inverted()@f),'sourceKnuckle':list(sum((neutral[digit(d,1,s)].translation for d in ('index','middle','ring','pinky')),Vector())/4-source_hand.translation),'sourceHandRotation':flat(source_hand.to_3x3()),'sourceFootRotation':flat(bind['DRIVER:RIG_Hill_'+s].to_3x3()),'fingerAxes':{},'thumbOffsets':{}}
  for d in ('thumb','index','middle','ring','pinky'):
   for i in (1,2,3):
    slots[d+str(i)+'.'+s.lower()]=names.index(digit(d,i,s))+1
    c['fingerAxes'][d+str(i)]=list(hand.to_quaternion().inverted()@rest[d+'.%02d.'%i+s].to_3x3().col[0])
  for i in (1,2,3):
   old=digit('thumb',i,s);new=rest['thumb.%02d.'%i+s];direction=bind[digit('thumb',i+1,s)].translation-bind[old].translation if i<3 else bind[old].translation-bind[digit('thumb',i-1,s)].translation
   c['thumbOffsets'][str(i)]=flat((bind[old].to_quaternion().inverted()@frame(direction,palm(bind,s)[1])@frame(new.to_3x3().col[1],n).inverted()@new.to_quaternion()).to_matrix())
  calibration[s.lower()]=c
  if fitted:
   foot_reference=Matrix([fitted['feet'][s]['referenceRotation'][i:i+3]for i in range(0,9,3)])
   c['sourceFootRotation']=flat(rest['foot.'+s].to_3x3()@foot_reference.inverted()@neutral['DRIVER:RIG_Hill_'+s].to_3x3())
  offsets={}
  for a,b in [('clavicle','upper_arm'),('upper_arm','forearm'),('forearm','hand'),('thigh','shin'),('shin','foot')]:
   normal=n if a=='forearm'else Vector((0,-1,0));q=frame(native[b+'.'+s]-native[a+'.'+s],normal)
   offsets[a]=flat((q.inverted()@rest[a+'.'+s].to_quaternion()).to_matrix())
  # Elbow bending uses a shared hinge plane; palm roll belongs to the wrist.
  q=frame(native['hand.'+s]-native['forearm.'+s],Vector((0,-1,0)))
  offsets['forearmHinge']=flat((q.inverted()@rest['forearm.'+s].to_quaternion()).to_matrix())
  limb_offsets[s]=offsets
 hips=(native['thigh.L']+native['thigh.R'])/2
 body_ref=frame(native['neck']-hips,Vector((0,-1,0)))
 hip_neutral=(src(neutral,'Leg_L')+src(neutral,'Leg_R'))/2
 neutral_up=src(neutral,'Nek')-hip_neutral
 body_neutral=frame(neutral_up,(src(neutral,'Leg_L')-src(neutral,'Leg_R')).cross(neutral_up))
 head_ref=frame(src(neutral,'Head')-src(neutral,'Nek'),Vector((0,-1,0)))
 head_native=frame(rest['head'].to_3x3().col[1],Vector((0,-1,0)))
 head_offset=head_native.inverted()@rest['head'].to_quaternion();head_q=head_ref@head_offset
 anchor=Vector(json.loads((ASSET/'adaptation.json').read_text())['headAnchor'])
 neck_vector=body_ref.inverted()@(native['head']-native['neck'])
 desired_neck=src(neutral,'Head')-head_q@anchor-body_neutral@neck_vector
 neck_offset=body_neutral.inverted()@(desired_neck-src(neutral,'Nek'))
 if fitted:neck_offset=Vector((0,0,0))
 torso=native['neck']-native['pelvis']
 data={'schema':3,'name':'HOTW adapted native humanoid','adapter':'native-humanoid','nodes':nodes,'sourceSlots':slots,'calibration':calibration,'limbOffsets':limb_offsets,'bodyBindRotation':flat(body_ref.to_matrix()),'bodyOffsets':{n:flat((body_ref.inverted()@rest[n].to_quaternion()).to_matrix())for n in ('pelvis','spine.01','spine.02','spine.03','neck')},'hipCenterOffset':list(body_ref.inverted()@(hips-native['pelvis'])),'spineFractions':{n:(native[n]-native['pelvis']).dot(torso)/torso.length_squared for n in ('spine.01','spine.02','spine.03')},'headReference':flat((head_ref@head_offset).to_matrix()),'sourceHeadRotation':flat(neutral['DRIVER:RIG_Head'].to_3x3()),'neckVector':list(neck_vector),'neckPositionOffset':list(neck_offset),'headAnchor':list(anchor),'sourceBind':{k:source['bind'][v-1]for k,v in slots.items()},'controls':{'c_root_master.x':{'bind':flat(rest['pelvis'])}},'provenance':{'body':'Supplied PlayerMOD character','rig':'Mixamo native hierarchy and weights','helmet':'HOTW owned helmet'}}
 if fitted:
  data['headReference']=fitted['headReference'];data['proportionFitVersion']=1
  chain=[hips]+[native[n]for n in('pelvis','spine.01','spine.02','spine.03','neck')]
  lengths=[(b-a).length for a,b in zip(chain,chain[1:])];total=sum(lengths);along=0;data['spineArcFractions']={}
  for n,size in zip(('pelvis','spine.01','spine.02','spine.03','neck'),lengths):along+=size;data['spineArcFractions'][n]=along/total
  data['spineAxisOffsets']={}
  for n,next_n in zip(('pelvis','spine.01','spine.02','spine.03','neck'),('spine.01','spine.02','spine.03','neck','head')):
   data['spineAxisOffsets'][n]=flat((frame(native[next_n]-native[n],Vector((0,-1,0))).inverted()@rest[n].to_quaternion()).to_matrix())
  data['hipOffsetInPelvis']=list(rest['pelvis'].to_quaternion().inverted()@(hips-native['pelvis']))
 (ASSET/'runtime-rig.json').write_text(json.dumps(data,separators=(',',':')))
 print('HUMANOID PROFILE',len(nodes),'nodes',flush=True)
if __name__=='__main__':run()
