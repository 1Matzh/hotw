# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Combine the fitted owned rig and reviewed continuous-cloth atlas."""
import bpy,sys,json,shutil,hashlib,argparse
from pathlib import Path
ASSET=Path(__file__).resolve().parents[1]/'assets/original_driver'
sys.path.insert(0,str(Path(__file__).parent))
from build_original_driver_rig import enable_arp
from refine_original_driver_textures import mesh_signature
target=ASSET/'driver-rigged.blend'
parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,default=ASSET/'driver-rigged-matched.blend')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else[])
baseline=ASSET/'fit-source';baseline.mkdir(exist_ok=True)
for name in ('driver-rigged.blend','skeleton-v2.json'):
 if not(baseline/name).exists():shutil.copy2(ASSET/name,baseline/name)
reference=ASSET.parents[1]/'experiments/driver-fit-reference';reference.mkdir(parents=True,exist_ok=True)
if not(reference/'overlay.json').exists():
 shutil.copy2(ASSET.parents[2]/'temp/driver-fit/baseline-overlay.json',reference/'overlay.json')
bpy.ops.wm.open_mainfile(filepath=str(args.input),load_ui=False,use_scripts=False);enable_arp()
bpy.context.preferences.filepaths.save_version=0
obj=bpy.data.objects['HOTW_Driver'];before=mesh_signature(obj.data)
names=[m.name for m in obj.data.materials]
for mat in list(bpy.data.materials):mat.name='Previous • '+mat.name
with bpy.data.libraries.load(str(ASSET/'texture-refinement/driver-cloth-atlas.blend'),link=False)as(source,destination):
 destination.materials=list(names)
for i,mat in enumerate(destination.materials):
 assert mat is not None;obj.data.materials[i]=mat
 # Keep packed atlases portable; expose paths to the reviewed local masters.
 for node in mat.node_tree.nodes:
  if node.type=='TEX_IMAGE'and node.image:
   assert node.image.packed_file
   node.image.filepath='//texture-refinement/'+Path(node.image.filepath).name
assert mesh_signature(obj.data)==before,'Material assignment changed geometry, UVs or face IDs'
for mat in destination.materials:
 if mat.name=='HOTW_Gloves':
  shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
  assert shader.inputs['Coat Weight'].default_value==0
obj['HOTW_stage']='Fitted original driver; continuous shared cloth with layered seams'
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=str(target))
report={'geometrySignature':before,'materials':names,'textureSource':'texture-refinement','referenceFit':'driver-fit.json','baselineOwnedRig':'fit-source/driver-rigged.blend'}
(ASSET/'integration.json').write_text(json.dumps(report,indent=2)+'\n')
print('INTEGRATED',target,flush=True)
