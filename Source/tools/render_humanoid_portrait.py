# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Render the approved native driver's actual posed mesh for the game menu."""
import bpy, argparse, sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('--input',type=Path,default=ROOT/'Source/assets/hotw_driver/driver-final.blend')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else[])
bpy.ops.wm.open_mainfile(filepath=str(args.input),load_ui=False,use_scripts=False)
obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig']
rig.data.pose_position='POSE';rig.animation_data.action=bpy.data.actions['HOTW • Steering'];bpy.context.scene.frame_set(1)
bpy.context.view_layer.update();center=rig.pose.bones['mixamorig6_Head'].head+Vector((0,0,-.19))
for other in list(bpy.data.objects):
 if other.type in('CAMERA','LIGHT'):bpy.data.objects.remove(other,do_unlink=True)
 elif other.type=='MESH'and other!=obj:other.hide_render=True
scene=bpy.context.scene;camera=bpy.data.objects.new('Menu camera',bpy.data.cameras.new('Menu camera'));scene.collection.objects.link(camera);scene.camera=camera;camera.data.type='ORTHO';camera.data.ortho_scale=.85;camera.location=center+Vector((.4,-3,1.7));camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
for name,offset,energy in(('Key',(1.5,-2,2),450),('Fill',(-2,-1,1),230),('Rim',(0,2,2),350)):
 light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light);light.location=center+Vector(offset);light.data.energy=energy;light.data.size=2.5;light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
scene.world=scene.world or bpy.data.worlds.new('Menu world');scene.world.color=(.08,.08,.08);scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True;scene.render.resolution_x=scene.render.resolution_y=1024;scene.render.resolution_percentage=100;scene.render.film_transparent=True;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA';scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=-.5
scene.render.filepath=str(ROOT/'Source/mod/ui/ui-vue/mods/hotw/assets/characters/default.png');bpy.ops.render.render(write_still=True)
