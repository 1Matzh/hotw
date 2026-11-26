# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Exercise the native trust boundary, including encoded external XML references."""
from pathlib import Path
import os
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
''')
print('PASS: native model/metadata validation rejects external and encoded references, declarations, invalid roots and out-of-character textures.')
