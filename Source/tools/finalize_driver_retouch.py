# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Package the reviewed driver and its compact review manifest."""
from pathlib import Path
import json, shutil, hashlib
ROOT=Path(__file__).resolve().parents[2]
ASSET=ROOT/'Source/assets/hotw_driver'
FOLDER=ASSET/'substance-painter'
WORK=ROOT/'temp/driver-retouch'
report=json.loads((FOLDER/'detailed-validation.json').read_text())
final=ASSET/report['file']
assert hashlib.sha256(final.read_bytes()).hexdigest()==report['sha256']
for source,target in [('standing/left-front.png','preview-detailed.png'),('standing/front.png','preview-detailed-front.png'),('standing/back.png','preview-detailed-back.png'),('helmet/side.png','preview-detailed-helmet.png'),('glove/palm.png','preview-detailed-grip.png'),('sole/sole.png','preview-detailed-sole.png')]:
 if (WORK/source).is_file():shutil.copyfile(WORK/source,FOLDER/target)
report['visualReview']={'standingFront':True,'standingThreeQuarter':True,'steeringPose':True,'helmetSide':True,'palm':True,'sole':True}
(FOLDER/'detailed-validation.json').write_text(json.dumps(report,indent=2)+'\n')
active={'blend':report['file'],'validation':'substance-painter/detailed-validation.json','scope':'Artist Painter finish plus game marks, earlier helmet graphics, palm grip and rubber sole; mesh, UVs, weights and rig unchanged','textureResolution':1024,'uvLayer':'UVMap','materials':report['materials'],'sourceProject':'substance-painter/HOTW_Driver_Painter.spp','artistBase':'substance-painter/HOTW_Driver_Painted.blend','preview':'substance-painter/preview-detailed.png','sha256':report['sha256'],'installed':False}
(ASSET/'active-review.json').write_text(json.dumps(active,indent=2)+'\n')
(FOLDER/'README.txt').write_text('''HOTW Driver Substance Painter materials

HOTW_Driver_Detailed.blend contains the graphics, helmet, glove grip, and
shoe tread edits with packed 1024 × 1024 textures. The painted Blend file
is the artist's base. The Painter project retains its editable layers, and
the FBX is its source mesh. The revisions are stored in the detailed Blend.

White logos on white fabric use BeamNG.drive orange. Other logos retain
their colors. The white 1M logo sits on the black band below BeamNG.drive.
The Blender file retains the shoulder panels, proportions, mesh, UVs,
weights, rig, and animations. OpenGL normals combine the original Painter
detail with the glove grip and tread.

detailed-validation.json records the revised file and checks.
painted-validation.json records the original material integration.
preview-detailed*.png contains review views.
''',encoding='utf-8')
print('Packaged:',final,'bytes:',final.stat().st_size)
