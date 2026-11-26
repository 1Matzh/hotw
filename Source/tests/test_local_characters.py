# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Discover local creation folders in the game and Hub without claiming source files."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime


with TemporaryDirectory() as temporary:
    profile = Path(temporary).resolve()
    (profile / 'settings').mkdir()
    character_root = profile / 'hotw/characters'
    folder = character_root / 'my-driver'
    folder.mkdir(parents=True)
    for name in ('fullbody.xml', 'fullbody.json', 'feet.json', 'materials.json', 'colors.json', 'thumbnail.png'):
        (folder / name).write_text('{}')
    details = {'id': 'my-driver', 'name': 'My Driver', 'author': 'Creator'}
    (folder / 'character.json').write_text(json.dumps(details))
    (folder / 'source.blend').write_bytes(b'keep source')
    (folder / 'fullbody.json').write_text(json.dumps({'meshes':{},'skeletonProfile':'hotw-humanoid-v4','boneCount':74}))
    assert not (folder / 'hotw-installed.json').exists()
    assert (folder / 'source.blend').read_bytes() == b'keep source'

    lua = LuaRuntime(unpack_returned_tuples=True)
    def table(value):
        if isinstance(value, dict):
            return lua.table_from({key: table(item) for key, item in value.items()})
        return value
    def read(path):
        file = profile / path.lstrip('/')
        return table(json.loads(file.read_text())) if file.is_file() else None
    lua.globals().jsonReadFile = read
    lua.globals().exists = lambda path: (profile / path.lstrip('/')).is_file()
    lua.globals().scan = lambda pattern: lua.table_from(
        sorted('/' + path.relative_to(profile).as_posix() for path in character_root.glob('*/' + pattern)))
    lua.execute("package.path=.....'/?.lua;'..package.path", (ROOT / 'mod/lua/common').as_posix())
    lua.execute('''
    function deepcopy(value) if type(value)~='table' then return value end local out={} for key,item in pairs(value) do out[key]=deepcopy(item) end return out end
    FS={fileExists=function(_,path)return exists(path)end,findFiles=function(_,root,pattern)return scan(pattern)end}
    invalidated=0
    package.loaded['hotw/characterColors']={busy=function()return false end}
    package.loaded['hotw/fullBodyRig']={invalidateShape=function()invalidated=invalidated+1 end}
    package.loaded['hotw/passengers']={clear=function()end}
    package.loaded['hotw/fullBodyRenderer']={clear=function()end}
    package.loaded['hotw/pedalTargets']={clear=function()end}
    characters=require('hotw/characters')
    assert(#characters.state().characters==2)
    assert(not characters.state().hubAvailable and not package.loaded['hotw/hubAddon'])
    assert(characters.find('my-driver').localCharacter and not characters.find('my-driver').downloaded)
    ''')
    details['revision'] = 2
    (folder / 'character.json').write_text(json.dumps(details))
    lua.execute("characters.refreshDownloads();assert(invalidated==1 and characters.find('my-driver').revision==2)")
    (folder / 'hotw-installed.json').write_text(json.dumps({'schema': 1, 'id': 'wrong'}))
    lua.execute("characters.refreshDownloads();assert(not characters.find('my-driver'))")
    (folder / 'hotw-installed.json').unlink()
    details['id'] = 'wrong'
    (folder / 'character.json').write_text(json.dumps(details))
    lua.execute("characters.refreshDownloads();assert(not characters.find('my-driver'))")
    assert (folder / 'source.blend').read_bytes() == b'keep source'

print('PASS: game and Hub discover local characters, reload revisions and reject incomplete or mismatched folders; creator source files preserved')
