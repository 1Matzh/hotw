# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Pack the artist's 1K Painter export into the unchanged native rigged blend."""
import bpy,json,hashlib,sys,math,argparse
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];FOLDER=ROOT/'Source/assets/hotw_driver/substance-painter';WORK=ROOT/'temp/painter-integration'
SETS=['01_Uniform','02_Gloves','03_Boots','04_Helmet_Fittings','05_Helmet_Shell','06_Visor']
FINAL=FOLDER/'HOTW_Driver_Painted.blend'
sys.path.insert(0,str(ROOT/'Source/tools'));from material_nodes import Nodes,layout

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def srgb(value):
 v=value/255.;return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

def build():
 WORK.mkdir(parents=True,exist_ok=True)
 manifest=json.loads((WORK/'export-manifest.json').read_text());source=FOLDER/'HOTW_Driver_Painter.blend'
 if not source.exists():source=FINAL
 bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
 if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];mesh=obj.data
 assert [m.name for m in mesh.materials]==SETS and [uv.name for uv in mesh.uv_layers]==['UVMap']
 snapshot={'positions':np.array([v.co[:]for v in mesh.vertices]),'weights':[[[g.group,g.weight]for g in v.groups]for v in mesh.vertices],'bones':{b.name:np.array(b.matrix_local)for b in rig.data.bones},'uv':np.array([u.uv[:]for u in mesh.uv_layers[0].data])}
 packed=[];constants=[]
 for slot,name in enumerate(SETS):
  mat=mesh.materials[slot];tree=mat.node_tree;tree.nodes.clear();t=Nodes(tree)
  bs=t.node('BsdfPrincipled','Painter PBR • '+name);out=t.node('OutputMaterial');t.set(out,'Surface',bs.outputs['BSDF']);uv=t.node('UVMap','Unchanged Substance UV');uv.uv_map='UVMap'
  def load(role,colorspace='Non-Color',meshmap=False):
   key=('mesh-maps/'if meshmap else'')+name+'_'+role+'.png';meta=manifest['files'][key]
   assert meta['size']==[1024,1024],(key,meta['size'])
   if meta['constant']:
    values=meta['min'][:3]
    if colorspace=='sRGB':value=tuple(srgb(v)for v in values)+(1.,)
    else:value=values[0]/255.
    constants.append({'source':key,'value':value});return value
   image=bpy.data.images.load(str(FOLDER/key),check_existing=False);image.name=name+' • '+role;image.colorspace_settings.name=colorspace
   image.pack();assert image.packed_file and hashlib.sha256(bytes(image.packed_file.data)).hexdigest()==meta['sha256']
   node=t.node('TexImage',('Baked mesh AO'if meshmap else'Original Painter '+role));node.image=image;node.interpolation='Linear';t.set(node,'Vector',uv.outputs['UV'])
   image.filepath='//packed/'+name+'_'+role+'.png'
   packed.append({'name':image.name,'source':key,'sha256':meta['sha256'],'size':[1024,1024],'colorspace':colorspace})
   return node.outputs['Color']
  color=load('BaseColor','sRGB');rough=load('Roughness');normal=load('Normal')
  metal=1. if slot in(3,5)else 0.
  bs.inputs['Metallic'].default_value=metal
  # Artist-controlled refinements stay as separate shader nodes. Source PNGs
  # are packed byte-for-byte; neither the paint nor its UVs are resampled.
  rough_scale=[.86,.66,.92,1.,.94,1.][slot]
  if isinstance(rough,(float,int)):t.set(bs,'Roughness',float(rough)*rough_scale)
  else:t.set(bs,'Roughness',t.mul(rough,rough_scale))
  normalmap=t.node('NormalMap','OpenGL normal • exported Height already combined');normalmap.uv_map='UVMap';normalmap.inputs['Strength'].default_value=[.95,.80,1.,1.,.85,1.][slot];t.set(normalmap,'Color',normal);t.set(bs,'Normal',normalmap.outputs['Normal'])
  ao_strength=[.12,.10,.16,.12,.08,0.][slot]
  if ao_strength:
   ao=load('ambient_occlusion',meshmap=True)
   factor=t.add(1.-ao_strength,t.mul(ao,ao_strength))
   multiply=t.node('MixRGB','Subtle local AO • preserve artist color');multiply.blend_type='MULTIPLY';t.set(multiply,0,1.);t.set(multiply,1,color);t.set(multiply,2,factor);color=multiply.outputs['Color']
  t.set(bs,'Base Color',color)
  if slot in(0,1):
   gray=t.node('RGBToBW','Fabric versus dark reinforcement');t.set(gray,'Color',color)
   fabric=t.ramp(gray.outputs['Val'],.09,.22);t.set(bs,'Sheen Weight',t.mul(fabric,.12))
   if slot==0:
    t.set(bs,'Roughness',t.mul(rough,t.add(.58,t.mul(fabric,.28))))
    t.set(normalmap,'Strength',t.add(.62,t.mul(fabric,.33)))
    mat['HOTW_leather_roughness_multiplier']=.58
   bs.inputs['Sheen Roughness'].default_value=.65
  elif slot==2:
   bs.inputs['Coat Weight'].default_value=.025;bs.inputs['Coat Roughness'].default_value=.35
  elif slot==4:
   bs.inputs['Coat Weight'].default_value=.12;bs.inputs['Coat Roughness'].default_value=.24
  elif slot==5:
   alpha=load('Alpha');t.set(bs,'Alpha',alpha)
   mat.surface_render_method='DITHERED';bs.inputs['Coat Weight'].default_value=.12;bs.inputs['Coat Roughness'].default_value=.08
  mat['HOTW_Painter_material']=True;mat['HOTW_export_resolution']=1024;mat['HOTW_normal_format']='OpenGL';mat['HOTW_roughness_multiplier']=rough_scale;mat['HOTW_AO_strength']=ao_strength
  layout(tree)
 for image in list(bpy.data.images):
  if image.type=='IMAGE'and not image.users:bpy.data.images.remove(image)
 rig.data.pose_position='POSE';rig.animation_data.action=bpy.data.actions['Reference • Standing'];bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 np.testing.assert_array_equal(snapshot['positions'],np.array([v.co[:]for v in mesh.vertices]));np.testing.assert_array_equal(snapshot['uv'],np.array([u.uv[:]for u in mesh.uv_layers[0].data]))
 assert snapshot['weights']==[[[g.group,g.weight]for g in v.groups]for v in mesh.vertices]
 for b in rig.data.bones:np.testing.assert_array_equal(snapshot['bones'][b.name],np.array(b.matrix_local))
 mesh.calc_loop_triangles();bpy.data.orphans_purge(do_recursive=True)
 assert all(i.packed_file and list(i.size)==[1024,1024]for i in bpy.data.images if i.type=='IMAGE')
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(FINAL),compress=True)
 report={'sourceBlankBlendSha256':digest(source),'blend':FINAL.name,'textureResolution':1024,'normalFormat':'OpenGL','vertices':len(mesh.vertices),'triangles':len(mesh.loop_triangles),'materials':SETS,'packedImages':packed,'constantMapsAsShaderValues':constants,'refinements':['Conservative roughness adjustment','Soft local AO','Cloth sheen','Paint clearcoat on shell','Original reflective blue visor'],'geometryUnchanged':True,'UVsUnchanged':True,'weightsUnchanged':True,'skeletonUnchanged':True,'displacementAddedAgain':False,'sourceProject': 'HOTW_Driver_Painter.spp','sourceProjectSha256':digest(FOLDER/'HOTW_Driver_Painter.spp'),'fileBytes':FINAL.stat().st_size,'sha256':digest(FINAL),'standaloneVerified':False}
 (FOLDER/'painted-validation.json').write_text(json.dumps(report,indent=2)+'\n');print('PACKED PAINTER DRIVER',len(packed),'1K images;',report['fileBytes'],'bytes',flush=True)

def validate(compress=False):
 report=json.loads((FOLDER/'painted-validation.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(FINAL),load_ui=False,use_scripts=False)
 obj=bpy.data.objects['HOTW_Driver'];mesh=obj.data;mesh.calc_loop_triangles()
 assert len(mesh.vertices)==report['vertices']and len(mesh.loop_triangles)==report['triangles']
 actual={i.name:i for i in bpy.data.images if i.type=='IMAGE'};assert len(actual)==len(report['packedImages'])
 for entry in report['packedImages']:
  image=actual[entry['name']];assert image.packed_file and list(image.size)==[1024,1024]
  assert hashlib.sha256(bytes(image.packed_file.data)).hexdigest()==entry['sha256']
  sample=float(image.pixels[0]);assert math.isfinite(sample)
 assert all(name in bpy.data.actions for name in['HOTW • Steering','HOTW • Horn','Reference • Standing'])
 if compress:
  bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(FINAL),compress=True);report['compressedBlend']=True
 report['standaloneVerified']=True;report['sha256']=digest(FINAL);report['fileBytes']=FINAL.stat().st_size
 (FOLDER/'painted-validation.json').write_text(json.dumps(report,indent=2)+'\n');print('VERIFIED standalone blend:',len(actual),'packed 1K images; original rig, UVs and paint retained',flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['build','validate','finalize']);args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);{'build':build,'validate':validate,'finalize':lambda:validate(True)}[args.action]()
