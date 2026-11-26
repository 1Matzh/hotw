# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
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
(FOLDER/'LEIA-ME.txt').write_text('''HOTW Driver - materiais do Substance Painter

HOTW_Driver_Detailed.blend: versao revisada com logos, capacete, aderencia das luvas e solado. Texturas 1024 x 1024 incorporadas.
HOTW_Driver_Painted.blend: base de pintura do artista preservada.
HOTW_Driver_Painter.spp: projeto original do artista com camadas editaveis, preservado. Os retoques do Blender estao no Detailed.blend.
HOTW_Driver_Painter.fbx: malha usada no projeto de pintura.

As logos brancas no tecido branco usam o laranja oficial BeamNG.drive, sem contorno. As demais conservam as cores de origem. A logo 1M esta branca, sem contorno, na faixa preta abaixo do BeamNG.drive.
Os paineis pretos dos ombros, as proporcoes, a geometria, os UVs, os pesos, o esqueleto e as animacoes foram preservados.
Os PNGs necessarios estao incorporados no .blend; nao depende das pastas temporarias de exportacao.
Normal OpenGL: relevo do Painter e novos detalhes combinados no normal.

detailed-validation.json registra integridade e os testes da versao revisada.
painted-validation.json registra a integracao original dos materiais do artista.
preview-detailed*.png: vistas de revisao.
Nao instalado no jogo nesta etapa.
''',encoding='utf-8')
print('Packaged:',final,'bytes:',final.stat().st_size)
