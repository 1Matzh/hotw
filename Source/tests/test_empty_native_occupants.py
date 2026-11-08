# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Empty geometry preserves native replay indices and seat/camera metadata."""
from pathlib import Path
import json, xml.etree.ElementTree as ET,sys
root=Path(__file__).resolve().parents[1];mod=root/'mod'
part=(mod/'vehicles/common/passengers/occupant_generic.jbeam').read_text()
assert part.count('"hotw_native_occupant_empty"')==2
assert '["character_torso"'not in part and '["nop", "character_head",'not in part
for section in ['"props"','"flexbodies"','"nodes"','"beams"','"camerasInternal"','"occupantSlots"','"cargoStorage"','"triggers2"']:
 assert section in part,'Native topology/reference section removed: '+section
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
print('PASS: invisible geometry, stable native prop/flex topology, retained seats/cameras, no visibility polling, manifest and Lua syntax.')
