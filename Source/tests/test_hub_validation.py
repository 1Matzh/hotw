# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Exercise the native trust boundary, including encoded external XML references."""
from pathlib import Path
import os
import json
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime

game = Path(os.environ.get('BEAMNG_GAME_ROOT', 'G:/SteamLibrary/steamapps/common/BeamNG.drive'))
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path", (game/'lua/common').as_posix())
lua.execute("package.path=.....'/?.lua;'..package.path", (root/'mod/lua/common').as_posix())
lua.execute("package.path=.....'/?.lua;'..package.path", (root/'addons/hotw-hub/mod/lua/common').as_posix())
lua.execute('''
local validate=require('hotw/hubValidation')
local prefix='<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema">'
validate.model(prefix..'<instance_geometry url="#body"/></COLLADA>','test-driver')
validate.model(prefix..'<image><init_from>/hotw/characters/test-driver/textures/a.png</init_from></image></COLLADA>','test-driver')
for _,model in ipairs({
 '<not-collada/>',prefix,prefix..'</COLLADA>'..prefix..'</COLLADA>',
 '<!DOCTYPE COLLADA [<!ENTITY x SYSTEM "file:///private">]>'..prefix..'</COLLADA>',
 prefix..'<instance_geometry url="https://example.invalid/body"/></COLLADA>',
 prefix..'<instance_geometry url="&#104;ttps://example.invalid/body"/></COLLADA>',
 prefix..'<image><init_from>../settings/private.png</init_from></image></COLLADA>',
 prefix..'<image><init_from>file:///private.png</init_from></image></COLLADA>',
 prefix..'<image><init_from>/hotw/characters/other/textures/a.png</init_from></image></COLLADA>'
})do assert(not pcall(validate.model,model,'test-driver'),'Untrusted model accepted')end
assert(not pcall(validate.metadata,'colors.json',{{material='other',field='diffuseMap',group='skin',source='/private',map='/private'}},'test-driver'))
assert(not pcall(validate.metadata,'feet.json',{},'test-driver'))
assert(not pcall(validate.metadata,'fullbody.json',{},'test-driver'))
local name='hotw_character_test_driver_body'
local material={class='Material',name=name,mapTo=name,version=1.5,Stages={{baseColorMap='/hotw/characters/test-driver/textures/a.png'}}}
local materials={[name]=material}
validate.materials(materials,'test-driver')
material.subSurface=true
material.subSurfaceIntensity=3/255
validate.materials(materials,'test-driver')
material.subSurfaceIntensity=0.0117647058823529462 -- Value decoded by BeamNG 0.40.6.
validate.materials(materials,'test-driver')
material.subSurfaceIntensity=3/255+1e-8
assert(not pcall(validate.materials,materials,'test-driver'))
material.subSurfaceIntensity=0.5
assert(not pcall(validate.materials,materials,'test-driver'))
material.subSurfaceIntensity=nil
assert(not pcall(validate.materials,materials,'test-driver'))
material.subSurfaceIntensity=3/255
material.Stages[1].baseColorMap='/hotw/characters/other/textures/a.png'
assert(not pcall(validate.materials,materials,'test-driver'))
''')
if len(sys.argv) > 1:
    sys.path.insert(0, str(root / 'tools'))
    from hotw_character_catalog import parse_catalog, verify_assets

    catalog = Path(sys.argv[1])
    entries = parse_catalog((catalog / 'catalog.json').read_bytes())
    validate_model = lua.eval("require('hotw/hubValidation').model")
    validate_metadata = lua.eval("require('hotw/hubValidation').metadata")
    validate_materials = lua.eval("require('hotw/hubValidation').materials")
    for entry in entries.values():
        directory = catalog / 'characters' / entry['id']
        verify_assets(directory, entry)
        materials = json.loads((directory / 'materials.json').read_bytes())
        validate_materials(lua.table_from(materials, recursive=True), entry['id'])
        validate_model((directory / 'fullbody.xml').read_text(encoding='utf-8'), entry['id'])
        for name in ('fullbody.json', 'feet.json', 'colors.json'):
            metadata = json.loads((directory / name).read_bytes())
            validate_metadata(name, lua.table_from(metadata, recursive=True), entry['id'])
    print(f'PASS: game and catalog validators accept all {len(entries)} characters.')
print('PASS: native materials, model and metadata validation accept the HOTW motion blur tag and reject invalid tags and external references.')
