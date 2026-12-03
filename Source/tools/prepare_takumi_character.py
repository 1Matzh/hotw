# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Prepare Takumi locally in an isolated authoring tree; never publish a catalog."""
from pathlib import Path
import hashlib
import json
import shutil
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image
import export_characters
import prepare_eye_rig
import render_character_portraits

SOURCE=Path(__file__).resolve().parents[1]
WORK=SOURCE/'experiments/takumi-authoring'
BUILD=WORK/'source'
MOD=BUILD/'mod'
OUTPUT=SOURCE.parent/'Dist/hotw-local-characters/takumi'

def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def prepare():
    rows=(SOURCE/'assets/ac_characters/info.txt').read_text(encoding='utf-8').splitlines()
    row=next(row for row in rows if row.startswith('takumi.kn5 - '))
    filename,credit=row.split(' - ',1);title,author=credit.rsplit(' - by ',1)
    author=' | '.join(part.strip()for part in author.split('|'))
    entry={'id':'takumi','name':title,'author':author,'nativeReady':True,
           **{key:'/hotw/characters/takumi/'+name for key,name in (
               ('model','fullbody.xml'),('meshes','fullbody.json'),('feet','feet.json'),('materials','materials.json'))},
           'thumbnail':'/ui/ui-vue/mods/hotw/assets/characters/takumi.png'}
    for relative in ('mod/hotw/rigged/driver.dae','mod/hotw/rigged/skeleton.json','mod/lua/common/hotw/fullBodyRig.lua','assets/ac_characters/'+filename):
        target=BUILD/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(SOURCE/relative,target)
    dump(MOD/'hotw/characters.json',{'schema':1,'characters':[entry]})
    dump(MOD/'hotw/main.materials.json',{})
    export_characters.ROOT=BUILD
    prepare_eye_rig.MOD=MOD
    export_characters.export_character(BUILD/'assets/ac_characters'/filename,'takumi',title,author)
    folder=MOD/'hotw/characters/takumi'
    materials=json.loads((folder/'materials.json').read_text(encoding='utf-8'))
    remapped={}
    for mat in materials.values():
        for field,ref in list(mat['Stages'][0].items()):
            if not field.endswith('Map'):continue
            if ref not in remapped:
                source=MOD/ref.lstrip('/');role='normal'if field=='normalMap'else'color'
                target=source.with_name(source.stem+'.'+role+'.png')
                Image.open(source).convert('RGBA').save(target,optimize=True)
                remapped[ref]='/'+target.relative_to(MOD).as_posix()
            mat['Stages'][0][field]=remapped[ref]
    colors=[]
    for name,mat in materials.items():
        index=int(name.rsplit('_',1)[1]);old=mat['Stages'][0];ref=old['diffuseMap']
        mat.update(dynamicCubemap=False,castShadows=True,materialTag0='hotw')
        if index in (0,2,3):
            # Keep the same subdued classic response used by the approved skin
            # materials. The source face atlas also contains the right eye.
            mat['version']=1
            mat['Stages']=[{'diffuseMap':ref,'diffuseColor':[1,1,1,1],
                            'specular':[.03,.03,.03,1],'specularPower':2**(3+13*(2/255)**2)}]
            field='diffuseMap'
        else:
            mat['version']=1.5
            stage={'baseColorMap':ref,'baseColorFactor':[1,1,1,1],
                   'metallicFactor':0,'roughnessFactor':.9 if index==1 else .88}
            mat.update(subSurface=True,subSurfaceIntensity=3/255)
            if old.get('normalMap'):stage.update(normalMap=old['normalMap'],normalMapStrength=.15)
            mat['Stages']=[stage];field='baseColorMap'
        if index in (3,4,5):colors.append({'material':name,'group':'skin'if index==3 else'clothing','map':ref,'source':ref,'field':field})
    dump(folder/'materials.json',materials)
    dump(folder/'colors.json',colors)
    dump(folder/'character.json',{'id':'takumi','name':title,'authors':[name.strip()for name in author.split('|')]})
    render_character_portraits.render(render_character_portraits.from_dae(folder),folder/'thumbnail.png')
    OUTPUT.mkdir(parents=True,exist_ok=True)
    for name in ('character.json','fullbody.xml','fullbody.json','feet.json','materials.json','colors.json','thumbnail.png'):
        shutil.copy2(folder/name,OUTPUT/name)
    for ref in sorted(set(remapped.values())):
        relative=Path(ref).relative_to('/hotw/characters/takumi')
        target=OUTPUT/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(MOD/ref.lstrip('/'),target)
    # Validate the canonical bone IDs, normalized skin and finite inverse binds.
    q=export_characters.Q;doc=E.parse(OUTPUT/'fullbody.xml').getroot()
    skeleton=json.loads((MOD/'hotw/rigged/skeleton.json').read_text())
    nodes={node.get('id')for node in doc.iter(q('node'))}
    assert all(bone['id']in nodes for bone in skeleton['bones'])
    for skin in doc.findall('.//'+q('skin')):
        sources={source.get('id'):source for source in skin.findall(q('source'))}
        inverse=next(n for n in skin.find(q('joints'))if n.get('semantic')=='INV_BIND_MATRIX')
        assert np.isfinite(np.fromstring(sources[inverse.get('source')[1:]].find(q('float_array')).text,sep=' ')).all()
        weights=skin.find(q('vertex_weights'));ref=next(n.get('source')[1:]for n in weights if n.get('semantic')=='WEIGHT')
        values=np.fromstring(sources[ref].find(q('float_array')).text,sep=' ')
        pairs=np.fromstring(weights.find(q('v')).text,sep=' ',dtype=int).reshape(-1,2)
        cursor=0
        for count in map(int,weights.find(q('vcount')).text.split()):
            assert abs(values[pairs[cursor:cursor+count,1]].sum()-1)<1e-5;cursor+=count
    files=[{'path':p.relative_to(OUTPUT).as_posix(),'size':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in sorted(OUTPUT.rglob('*'))if p.is_file()]
    report=json.loads((OUTPUT/'fullbody.json').read_text())
    dump(WORK/'validation.json',{'id':'takumi','name':title,'author':author,'bones':len(skeleton['bones']),
         'triangles':sum(m['triangles']for m in report['meshes']),'meshes':len(report['meshes']),
         'bytes':sum(f['size']for f in files),'sourceSha256':hashlib.sha256((SOURCE/'assets/ac_characters'/filename).read_bytes()).hexdigest(),'files':files})
    print('Local character ready:',OUTPUT,flush=True)

if __name__=='__main__':prepare()
