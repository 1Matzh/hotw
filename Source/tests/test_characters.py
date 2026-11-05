# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Validate real packaged characters, shared binds, toe IK and transactional choice."""
from pathlib import Path
import json
import sys
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
sys.path.insert(0,str(ROOT/'tools/vendor'))
from export_characters import reference, Q
from export_pedal_contacts import arrays
from lupa.luajit21 import LuaRuntime

catalog=json.loads((ROOT/'mod/hotw/characters.json').read_text())['characters']
assert len(catalog)==9 and len({s['id'] for s in catalog})==9
assert {'senna','robocop'} <= {s['id']for s in catalog}
_,meta,neutral,binds=reference()
bone_ids={b['id'] for b in meta['bones']}
lua=LuaRuntime(unpack_returned_tuples=True)
def table(value):
    if isinstance(value,dict):return lua.table_from({k:table(v) for k,v in value.items()})
    if isinstance(value,list):return lua.table_from([table(v) for v in value])
    return value
memory={'/settings/hotw/character.json':{'schema':1,'character':'default','colors':{'default':{'clothing':{'hue':30,'strength':.5,'lightness':0,'mode':'hue'}}},'metadata':'keep'}}
fail_next_save=[False]
def json_read(path):
    if path in memory:return table(memory[path])
    p=ROOT/'mod'/path.lstrip('/')
    return table(json.loads(p.read_text())) if p.exists() else None
def json_write(path,value,*args):
    assert path=='/settings/hotw/character.json','Character selection must not rewrite any calibration or visibility file'
    def plain(v):
        return {k:plain(x) for k,x in v.items()} if hasattr(v,'items') else v
    memory[path]=plain(value)
    if fail_next_save[0]:fail_next_save[0]=False;return False
    return True
lua.globals().jsonReadFile=json_read
lua.globals().jsonWriteFile=json_write
lua.globals().readFile=lambda p:(ROOT/'mod'/p.lstrip('/')).read_text()
lua.globals().asset_exists=lambda p:p in memory or (ROOT/'mod'/p.lstrip('/')).exists()
def remove_setting(path):
    assert path=='/settings/hotw/character.json'
    memory.pop(path,None)
lua.globals().remove_setting=remove_setting
lua.execute("package.path=.....'/?.lua;'..package.path",str(ROOT/'mod/lua/common').replace('\\','/'))
lua.execute('''
FS={fileExists=function(_,p) return asset_exists(p) end,directoryCreate=function() end,removeFile=function(_,p) remove_setting(p) end}
function deepcopy(t) if type(t)~='table' then return t end local r={} for k,v in pairs(t) do r[k]=deepcopy(v) end return r end
function log() end
''')
rig=lua.eval("require('hotw/fullBodyRig')")
clip=(ROOT/'mod/hotw/rigged/driver.dae').read_text()
identity=table(np.eye(4).ravel().tolist())
triangle_total=0
all_meshes=set()
for character in catalog:
    for field in ('model','meshes','feet','materials','thumbnail'):
        assert (ROOT/'mod'/character[field].lstrip('/')).is_file(),(character['id'],field)
    with Image.open(ROOT/'mod'/character['thumbnail'].lstrip('/')) as image:
        assert image.size==(256,256)
    doc=E.parse(ROOT/'mod'/character['model'].lstrip('/')).getroot()
    assert '<COLLADA ' in (ROOT/'mod'/character['model'].lstrip('/')).read_text()[:500],'Native importer requires the default COLLADA namespace'
    nodes={n.get('id') for n in doc.findall('.//'+Q('node')) if n.get('type')=='JOINT'}
    assert nodes==(bone_ids|{'hotw_pose_clock'} if character.get('nativeReady') else bone_ids)
    assert len(doc.findall('.//'+Q('channel')))==(1 if character.get('nativeReady') else 0)
    report=json.loads((ROOT/'mod'/character['meshes'].lstrip('/')).read_text())
    geometries={g.get('id'):g for g in doc.findall('.//'+Q('geometry'))}
    assert not (set(geometries)&all_meshes),'Global vehicle mesh names collide between characters'
    all_meshes.update(geometries)
    if character['id']!='default':assert character['model'].endswith('.xml'),'Inactive characters must not be imported by vehicle DAE discovery'
    assert set(geometries)=={m['name'] for m in report['meshes']}
    materials=json.loads((ROOT/'mod'/character['materials'].lstrip('/')).read_text())
    if character['id']=='default':materials.update(json.loads((ROOT/'mod/hotw/main.materials.json').read_text()))
    for mat in materials.values():
        for key,value in mat['Stages'][0].items():
            if key.endswith('Map'):assert (ROOT/'mod'/value.lstrip('/')).exists()
    actual_triangles=0
    for controller in doc.findall('.//'+Q('skin')):
        name=controller.get('source')[1:]
        mesh=geometries[name].find(Q('mesh'))
        for raw in mesh.findall(Q('source')+'/'+Q('float_array')):
            assert np.isfinite(np.fromstring(raw.text,sep=' ')).all()
        tri=mesh.find(Q('triangles'))
        assert tri.get('material') in materials
        if 'neck_cover' not in name:actual_triangles+=int(tri.get('count'))
        joint_names=controller.find(Q('source')+'/'+Q('Name_array')).text.split()
        inverse=np.fromstring(controller.findall(Q('source')+'/'+Q('float_array'))[0].text,sep=' ').reshape(-1,4,4)
        for name,inverse_bind in zip(joint_names,inverse):
            if name in {'joint_55','joint_56'}:continue # Per-character eyeball centers are verified separately.
            expected=binds[name].copy()
            if character.get('nativeReady'):expected[:3,:]*=np.linalg.norm(next(iter(neutral.values()))[:3,0])
            np.testing.assert_allclose(inverse_bind,expected,atol=2e-6)
        weights=np.fromstring(controller.findall(Q('source')+'/'+Q('float_array'))[1].text,sep=' ')
        vw=controller.find(Q('vertex_weights'))
        count=np.fromstring(vw.find(Q('vcount')).text,sep=' ',dtype=int)
        pair=np.fromstring(vw.find(Q('v')).text,sep=' ',dtype=int).reshape(-1,2)
        assert (count>=1).all() and (count<=4).all()
        assert pair[:,0].min()>=0 and pair[:,0].max()<len(joint_names)
        np.testing.assert_allclose(np.add.reduceat(weights[pair[:,1]],np.r_[0,np.cumsum(count)[:-1]]),1,atol=2e-6)
        if character['id']=='robocop'and tri.get('material')=='hotw_character_robocop_13':
            assert (count==1).all(),'Rigid toe plates were blended into the calf'
            bone_names={b['id']:b['name']for b in meta['bones']}
            assert all(bone_names[joint_names[j]].endswith(('RIG_Hill_L','RIG_Hill_R'))for j in pair[:,0]),'Toe armour still follows the calf extension'
    if character['id']!='default':
        assert report['author']=='taikoro3'
        assert actual_triangles==report['sourceTriangles'],'Source triangles were lost'
        assert report['calfSkin']['vertices']>0
    if character['id']in {'senna','robocop'}:assert report['wristSkin']['vertices']>0
    if character['id']=='robocop':assert report['bootSkin']['rigid']and report['bootSkin']['vertices']>0
    triangle_total+=actual_triangles
    spec=rig.prepare(clip,character['feet'])
    for side in ('L','R'):
        for position in ([-.15,-.45,-.25],[-.02,-.48,-.31],[-.3,-.7,-.5]):
            target={'position':position,'normal':[0,1,0],'forward':[0,0,1]}
            _,pose=rig.pose(spec,.5,identity,None,None,0,0,table({side:target}))
            ankle=np.array([pose[spec.legs[side].ankle][i] for i in range(1,17)]).reshape(4,4)
            toe=np.array([spec.feet[side].position[i] for i in range(1,4)])
            np.testing.assert_allclose(ankle[:3,3]+ankle[:3,:3]@toe,position,atol=1e-7)
    shape=rig.shape(character['model'],character.get('nativeReady',False))
    native=E.fromstring(shape)
    assert len(native.findall('.//'+Q('channel')))==1
    assert len([n for n in native.findall('.//'+Q('node')) if n.get('type')=='JOINT'])==len(meta['bones'])+1
    print('PASS:',character['id'],actual_triangles,'triangles; shared skeleton/binds, materials, partitions, measured toes and native clock.',flush=True)

# Isolate presentation replacement to exercise persistence and rollback errors.
lua.execute('''
applied={};failCharacter=nil;resetPedals=0
package.loaded['hotw/fullBodyRenderer']={setCharacter=function(s) applied[#applied+1]=s.id;if s.id==failCharacter then error('injected native import failure') end end,clear=function() end}
package.loaded['hotw/pedalTargets']={clear=function() resetPedals=resetPedals+1 end}
local characters=require('hotw/characters')
assert(characters.current().id=='default')
assert(characters.select('../outside').success==false and #applied==0)
local realExists=FS.fileExists
FS.fileExists=function(_,p) return p~='/hotw/characters/ada/feet.json' and realExists(FS,p) end
assert(characters.select('ada').success==false and #applied==0,'Missing asset replaced the working actor')
FS.fileExists=realExists
for _,character in ipairs(characters.state().characters) do assert(characters.select(character.id).success) end
assert(characters.select('t-800').success)
assert(characters.current().id=='t-800')
characters.clearSession();assert(characters.current().id=='t-800','Saved character was not restored')
failCharacter='ada'
assert(characters.select('ada').success==false)
assert(characters.current().id=='t-800' and applied[#applied]=='t-800','Failed import did not restore previous actor')
failCharacter=nil
assert(characters.select('default').success)
local count=#applied;assert(characters.select('default').success and #applied==count,'Repeated selection rebuilt the actor')
''')
fail_next_save[0]=True
lua.execute("local s=require('hotw/characters');assert(s.select('ada').success==false and s.current().id=='default')")
assert memory['/settings/hotw/character.json']['character']=='default','Failed save changed persisted character'
assert memory['/settings/hotw/character.json']['metadata']=='keep' and memory['/settings/hotw/character.json']['colors']['default']['clothing']['hue']==30,'Selection erased appearance preferences or metadata'
memory['/settings/hotw/character.json']={'schema':1,'character':'removed_character'}
lua.execute("local s=require('hotw/characters');s.clearSession();assert(s.current().id=='default')")
print('PASS:',len(catalog),'characters,',triangle_total,'preserved source triangles; saved selection, unknown IDs, missing selection fallback and import rollback; no calibration writes.')
