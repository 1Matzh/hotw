# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Empty geometry preserves native replay indices and seat/camera metadata."""
from pathlib import Path
import json, xml.etree.ElementTree as ET,sys
root=Path(__file__).resolve().parents[1];mod=root/'mod'
assert not (mod/'vehicles/common/passengers/occupant_generic.jbeam').exists()
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
dae=ET.parse(mod/'vehicles/common/passengers/hotw_native_occupant_empty.dae')
assert dae.find('.//c:geometry',ns).attrib['name']=='hotw_native_occupant_empty'
assert dae.find('.//c:triangles',ns).attrib['material']=='hotw_anchor'
assert dae.find('.//c:triangles',ns).attrib['count']=='1'
material=json.loads((mod/'hotw/main.materials.json').read_text())['hotw_anchor']
assert material['translucent']and not material['castShadows']and material['Stages'][0]['diffuseColor']==[0,0,0,0]
for path in (mod/'lua').rglob('*.lua'):
 text=path.read_text(encoding='utf-8-sig')
 assert 'officialDriver'not in text and 'passengerOccupants'not in text,'Obsolete native visibility path remains: '+str(path)
manifest=set((root/'package-files.txt').read_text().splitlines())
assert manifest=={p.relative_to(mod).as_posix()for p in mod.rglob('*')if p.is_file()}
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime();compile=lua.eval('function(source,name)local f,e=loadstring(source,name);assert(f,e)end')
for path in (mod/'lua').rglob('*.lua'):compile(path.read_text(encoding='utf-8-sig'),str(path))
lua.globals().extension=(mod/'lua/ge/extensions/hotw.lua').read_text()
lua.execute('''
local enabled, mounted, removed=true,true,false
local blank=setmetatable({}, {__index=function()return function()end end})
local settings={get=function()return {general={enabled=enabled}}end}
local wheels={unregister=function()removed=true end}
function require(name)
  return name=='hotw/uiSettings' and settings or name=='hotw/wheelSettings' and wheels or blank
end
FS={fileExists=function()return mounted end}
local hotw=assert(loadstring(extension))()
local function vehicle()
  return {props={{mesh='character_head',partPath='/c/occupant_generic',cid=4},
                {mesh='character_head',partPath='/custom/dummy',cid=5}},
          flexbodies={{mesh='character_torso',partPath='/c/occupant_generic',cid=8}},
          occupantSlots={FL={}},camerasInternal={FL={}}}
end
local data=vehicle()
hotw.onJbeamLoadingPhase2(nil,1,data)
assert(data.props[1].mesh=='hotw_native_occupant_empty' and data.props[1].cid==4)
assert(data.flexbodies[1].mesh=='hotw_native_occupant_empty' and data.flexbodies[1].cid==8)
assert(data.props[2].mesh=='character_head' and data.occupantSlots.FL and data.camerasInternal.FL)
enabled=false
data=vehicle();hotw.onJbeamLoadingPhase2(nil,1,data)
assert(data.props[1].mesh=='character_head' and data.flexbodies[1].mesh=='character_torso')
hotw.onModDeactivated({modID='HANDSONTHEWHEEL'});assert(not removed)
mounted=false;hotw.onModDeactivated({modID='OTHER'});assert(not removed)
hotw.onModDeactivated({modID='HANDSONTHEWHEEL'});assert(removed)
''')
print('PASS: Bob geometry follows HOTW enablement, seat topology remains intact and only the HOTW unmount removes its menu.')
