# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Generate classic skin and PBR surface materials from preserved definitions."""
from pathlib import Path
from io import BytesIO
import json
import math
import numpy as np
from PIL import Image
from read_kn5 import read

ROOT=Path(__file__).resolve().parents[1]
MOD=ROOT/'mod'
LEGACY=ROOT/'assets/character_materials_legacy'
SKIN={'ada':{4,6,8,9},'brian':{1,3,4,5},'james_bond':{1,3},
      'rinoa':{0,3,4,8,9,10,11,12,18},'senna':{7,8},'robocop':{14,20}}
HAIR={'ada':{8},'rinoa':{4,8,9,10,11,12},'senna':{8}}
EYES={'ada':{7},'brian':{2},'james_bond':{2},'rinoa':{5},'robocop':{20},'t-800':{3}}
CLASSIC={'senna':{8}}
DERMIS={'default':{5},'ada':{4,9},'brian':{1,3,4,5},'james_bond':{1,3},
        'rinoa':{0,3,18},'senna':{7},'robocop':{14}}

def cooker_size(size):return tuple(max(16,2**round(math.log2(n)))for n in size)

def save_texture(path,image):
    size=cooker_size(image.size)
    if image.size!=size:image=image.resize(size,Image.Resampling.LANCZOS)
    if path.exists():
        previous=Image.open(path)
        unchanged=previous.mode==image.mode and previous.size==image.size and previous.tobytes()==image.tobytes()
        previous.close()
        if unchanged:return
    path.with_suffix('.dds').unlink(missing_ok=True)
    image.save(path,optimize=True)

def glove_albedo(image):
    # Keep the panel detail while matching the black under the helmet.
    # Using luminance removes the old baked colored reflections.
    pixels=np.asarray(image.convert('RGB'),dtype=np.float32)/255
    luminance=pixels@np.array([.2126,.7152,.0722])
    value=.008+.11*np.sqrt(luminance)
    return Image.fromarray(np.round(np.repeat(value[:,:,None],3,axis=2)*255).astype('uint8'))


def environment_overlays(model):
    """AC reflection shells may exactly repeat an already rendered surface."""
    meshes=[n for n in model['nodes']if n['kind']==3]
    overlays=set()
    for node in meshes:
        index=node['material']
        if 'env'not in model['materials'][index]['name'].lower():continue
        for other in meshes:
            if other['material']==index or 'env'in model['materials'][other['material']]['name'].lower():continue
            if node['vertices']==other['vertices']and node['indices']==other['indices']and node['bones']==other['bones']:
                overlays.add(index);break
    return overlays

def dump(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def convert_all():
    catalog=json.loads((MOD/'hotw/characters.json').read_text())['characters']
    report={}
    for char in catalog:
        cid=char['id'];path=MOD/char['materials'].lstrip('/')
        current=json.loads(path.read_text())
        baseline=LEGACY/(cid+'.json')
        if baseline.exists():
            legacy=json.loads(baseline.read_text())
        else:
            legacy=current
        model=read(ROOT/'assets/ac_characters'/(cid+'.kn5')) if cid!='default' else read(ROOT/'assets/ac_sdk/driver.kn5')
        overlays=environment_overlays(model)
        migrated={}
        def texture(ref,role):
            if not ref:return None
            if ref in migrated:return migrated[ref]
            source=MOD/ref.lstrip('/')
            if ref.endswith('.'+role+'.png'):
                image=Image.open(source)
                if image.size!=cooker_size(image.size):save_texture(source,image.copy())
                image.close()
                return ref
            target=source.with_name(source.stem+'.'+role+'.png')
            if source.exists():
                if cid!='default' and source.stem.isdigit():
                    target.with_suffix('.dds').unlink(missing_ok=True)
                    source.replace(target)
                else:save_texture(target,Image.open(source).convert('RGBA'))
            assert target.exists(),target
            image=Image.open(target)
            if image.size!=cooker_size(image.size):save_texture(target,image.copy())
            image.close()
            result='/'+target.relative_to(MOD).as_posix();migrated[ref]=result
            return result
        def data_map(filename,image):
            target=path.parent/'pbr'/filename
            target.parent.mkdir(exist_ok=True)
            save_texture(target,image)
            return '/'+target.relative_to(MOD).as_posix()
        def original_image(name):return Image.open(BytesIO(model['textures'][name])).convert('RGB')
        output={};summary=[]
        for name,old in legacy.items():
            # The original driver's shared sleeves/gloves live in a second file.
            if name=='hotw_anchor':output[name]=old;continue
            stage=old['Stages'][0]
            stage['diffuseMap']=texture(stage['diffuseMap'],'color')
            if stage.get('normalMap'):stage['normalMap']=texture(stage['normalMap'],'normal')
            index=int(name.rsplit('_',1)[-1])
            source=model['materials'][index]
            if index in DERMIS.get(cid,set())or index in CLASSIC.get(cid,set()):
                # The classic shader exposes skin specular independently of its
                # diffuse response, unlike the fixed dielectric response in PBR.
                skin_stage={'diffuseMap':stage['diffuseMap'],'diffuseColor':[1,1,1,1],
                            'specular':[.03,.03,.03,1],'specularPower':2**(3+13*(2/255)**2)}
                if stage.get('normalMap'):
                    skin_stage.update(normalMap=stage['normalMap'],normalMapStrength=.15)
                mat={k:v for k,v in old.items()if k!='Stages'}
                mat.update(version=1,dynamicCubemap=False,castShadows=True,materialTag0='hotw',Stages=[skin_stage])
                output[name]=mat
                summary.append({'material':name,'version':1,'metallic':0,'roughness':253/255,
                                'maps':[k for k in skin_stage if k.endswith('Map')]})
                continue
            cutout=source['alphaTested']
            group='skin' if index in SKIN.get(cid,set())else'clothing'
            rough=.58 if group=='skin' else .82
            metallic=0.;coat=0.
            if index in EYES.get(cid,set()):rough=.16
            if cid=='ada'and index in {2,10}:metallic=.75;rough=.3
            if cid=='robocop'and index not in {0,1,14,20}:metallic=1.;rough=.28
            if cid=='t-800':metallic=0. if index==3 else 1.;rough=.2
            if cid=='dummy_robot':rough=.5
            if cid=='default':
                rough=.3 if name in {'hotw_full_0','hotw_full_1'}else .12 if name in {'hotw_full_2','hotw_full_3'}else .58 if name=='hotw_full_5'else .82
                coat=.5 if name in {'hotw_full_0','hotw_full_1'}else 0
            pbr={'baseColorMap':stage['diffuseMap'],'baseColorFactor':[1,1,1,1],
                 'metallicFactor':metallic,'roughnessFactor':rough}
            alpha=Image.open(MOD/stage['diffuseMap'].lstrip('/')).convert('RGBA').getchannel('A')
            invisible=source['blendMode']!=0 and alpha.getextrema()[1]==0
            if cutout and alpha.getextrema()[0]<old.get('alphaRef',90):
                pbr['opacityMap']=data_map(name+'-opacity.data.png',alpha)
                pbr['opacityFactor']=1.
            if stage.get('normalMap'):pbr['normalMap']=stage['normalMap']
            if cid=='robocop'and index in {0,1}:pbr['normalMapStrength']=.2
            if group=='skin':pbr['normalMapStrength']=.35
            if cid=='rinoa'and index in {4,8,9,10,11,12}:
                pbr.update(roughnessFactor=.78,normalMapStrength=.2)
            if index in overlays:pbr['opacityFactor']=0
            if invisible:pbr['opacityFactor']=0
            if coat:pbr.update(clearCoatFactor=coat,clearCoatRoughnessFactor=.2)
            if source:
                maps=source['mappings'];packed=maps.get('txMaps','')
                if cid=='default'and maps.get('txNormal')and '_OS.'not in maps['txNormal']:
                    pbr['normalMap']=data_map(f'default-{index}.normal.png',original_image(maps['txNormal']))
                # Only explicitly named ORM textures have a known channel layout.
                # AC txMaps often points at albedo, specular or a placeholder.
                if '_orm' in packed.lower():
                    channels=original_image(packed).split()
                    pbr['ambientOcclusionMap']=data_map(f'{index}-ao.data.png',channels[0])
                    pbr['roughnessMap']=data_map(f'{index}-roughness.data.png',channels[1])
                    pbr['roughnessFactor']=1.
                    if group!='skin':
                        pbr['metallicMap']=data_map(f'{index}-metallic.data.png',channels[2]);pbr['metallicFactor']=1.
                elif 'occlusion' in packed.lower()or '_ao.'in packed.lower():
                    pbr['ambientOcclusionMap']=data_map(f'{index}-ao.data.png',original_image(packed).convert('L'))
                if cid=='dummy_robot':
                    pbr['metallicMap']=data_map('robot-metallic.data.png',original_image(maps['txDetail']).convert('L'));pbr['metallicFactor']=1.
                if cid=='t-800'and index!=3:
                    # Requested gritty metal treatment: albedo drives occlusion.
                    pbr['ambientOcclusionMap']=data_map(f'{index}-albedo-ao.data.png',original_image(maps['txDiffuse']).convert('L'))
                if cid=='t-800'and index==3:
                    pixels=np.asarray(original_image(maps['txDiffuse']))
                    red=(pixels[:,:,0]>100)&(pixels[:,:,0]>pixels[:,:,1]*1.8)&(pixels[:,:,0]>pixels[:,:,2]*1.8)
                    emission=np.zeros_like(pixels);emission[red]=[255,0,0]
                    assert 0<red.mean()<.1,'Eye emission mask escaped the red LEDs'
                    pbr.update(emissiveMap=data_map('eyes-emission.color.png',Image.fromarray(emission)),
                               emissiveFactor=[1,1,1,1],emissiveIntensityNits=800)
            if index in HAIR.get(cid,set()):
                pbr.update(roughnessFactor=.9,normalMapStrength=.12,metallicFactor=0)
            if cid=='robocop'and index in {0,1}:
                pbr.update(baseColorMap=data_map('glove-albedo.color.png',glove_albedo(original_image(source['mappings']['txDiffuse']))),
                           metallicFactor=1.,roughnessFactor=.28,normalMapStrength=.15)
            mat={k:v for k,v in old.items()if k!='Stages'}
            # In AC an opaque material's albedo alpha may carry unrelated data.
            # Preserve alpha cuts only where the source material requests them.
            mat['alphaTest']=cutout or index in overlays or invisible
            # Rinoa supplies separate inward/outward hair cards. Rendering
            # both sides of both cards reintroduces coplanar depth fighting.
            if cid=='rinoa'and index in {8,9,10,11}:mat['doubleSided']=False
            # Skin and fabric do not need the vehicle's sharp environment reflection.
            # Keep reflections for eyes, helmet/visor and the metal accessories.
            reflective=cid in {'t-800','dummy_robot'}or pbr['metallicFactor']>0 or index in EYES.get(cid,set())or(cid=='default'and index<4)
            if not reflective and index not in DERMIS.get(cid,set())and index not in HAIR.get(cid,set()):
                if 'roughnessMap'not in pbr:pbr['roughnessFactor']=max(.88,pbr['roughnessFactor'])
                pbr['normalMapStrength']=min(.15,pbr.get('normalMapStrength',1))
            mat.update(version=1.5,dynamicCubemap=reflective,materialTag0='hotw',Stages=[pbr])
            if cid!='default':
                if index in EYES.get(cid,set()):
                    pbr.pop('roughnessMap',None)
                    pbr['roughnessFactor']=253/255
                else:
                    mat.update(subSurface=True,subSurfaceIntensity=3/255)
            output[name]=mat;summary.append({'material':name,'version':1.5,'metallic':pbr['metallicFactor'],'roughness':pbr['roughnessFactor'],'maps':[k for k in pbr if k.endswith('Map')]})
        dump(baseline,legacy);dump(path,output);report[cid]=summary
        for name,mat in output.items():
            if name=='hotw_anchor'or 'opacityMap'in mat['Stages'][0]:continue
            for suffix in ('png','dds'):
                (path.parent/'pbr'/f'{name}-opacity.data.{suffix}').unlink(missing_ok=True)
    # The original driver's arm-only mesh also uses these materials.
    path=MOD/'hotw/main.materials.json';baseline=LEGACY/'shared.json'
    current=json.loads(path.read_text())
    old=json.loads(baseline.read_text())if baseline.exists()and current['hotw_sleeves'].get('version')==1.5 else current
    output={}
    sdk=read(ROOT/'assets/ac_sdk/driver.kn5')
    for name,mat in old.items():
        if name=='hotw_anchor':output[name]=mat;continue
        stage=mat['Stages'][0];ref=stage['diffuseMap'];source=MOD/ref.lstrip('/')
        target=source if source.name.endswith('.color.png')else source.with_name(source.stem+'.color.png')
        if target!=source:save_texture(target,Image.open(source).convert('RGBA'))
        stage['diffuseMap']='/'+target.relative_to(MOD).as_posix()
        normal=sdk['materials'][7 if name=='hotw_sleeves'else 6]['mappings']['txNormal']
        normal_path=MOD/'hotw/pbr'/(name+'.normal.png');normal_path.parent.mkdir(exist_ok=True)
        save_texture(normal_path,Image.open(BytesIO(sdk['textures'][normal])).convert('RGB'))
        output[name]={**mat,'version':1.5,'dynamicCubemap':True,'Stages':[{
            'baseColorMap':stage['diffuseMap'],'baseColorFactor':[1,1,1,1],
            'normalMap':'/'+normal_path.relative_to(MOD).as_posix(),
            'normalMapStrength':.25 if name=='hotw_gloves'else .5,
            'metallicFactor':0,'roughnessFactor':.82 if name=='hotw_sleeves'else .65}]}
    dump(baseline,old);dump(path,output)
    dump(ROOT/'assets/character_pbr_report.json',report)
    print('Prepared classic skin / PBR materials for',len(catalog),'characters; conversion sources preserved.')

if __name__=='__main__':convert_all()
