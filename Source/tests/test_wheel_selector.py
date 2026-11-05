# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Use real official part definitions to test wheel selection and native binding."""
from pathlib import Path
from zipfile import ZipFile
import json
import re
import sys
root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/'tools'), str(root/'tools/vendor')]
from export_wheel_catalog import decode_jbeam, AUXILIARY
from lupa.luajit21 import LuaRuntime
lua = LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v, dict): return lua.table_from({k:table(x) for k,x in v.items()})
    if isinstance(v, list): return lua.table_from([table(x) for x in v])
    return v
catalog = json.loads((root/'mod/hotw/wheelCatalog.json').read_text(encoding='utf-8'))
lua.globals().jsonReadFile = lambda p: table(catalog) if p=='/hotw/wheelCatalog.json' else None
lua.execute("package.path=.....'/?.lua;'..package.path", str(root/'mod/lua/common').replace('\\','/'))
selector = lua.eval("require('hotw/wheelSelector')")
lua.execute('''
local s=require('hotw/wheelSelector')
local p={func='steering',mesh='mod_custom_wheel',pid=0}
local other={func='steering',mesh='another_wheel',pid=2}
local props={p,other}
local picked=s.select(props,true)
for i=1,20 do assert(s.select(props,true)==picked)end
picked.hidden=true
local replacement=s.select(props,true);assert(replacement~=picked and replacement,'Hidden wheel retained by live cache')
props[replacement==p and 1 or 2]={func='steering',mesh='replacement_wheel',pid=3}
assert(s.select(props,true).mesh=='replacement_wheel','Replaced prop retained by live cache')
p.hidden=nil
assert(s.select({p,{func='steering',mesh='mod_custom_column',pid=1}},true)==p)
assert(s.select({{func='steering',mesh='mod_custom_wheel',disabled=true}},false)==nil)
assert(s.select({{func='steering',mesh='mod_custom_wheel',hidden=true}},false)==nil)
assert(s.select({{func='steering',mesh='mod_custom_wheel'}},true)==nil)
assert(s.select({{func='steering',mesh='mod_custom_wheel'}},false)~=nil)
assert(s.select({{func='other',mesh='etk800_steer',pid=1}},true)==nil)
assert(s.select({{func='steering',mesh='sbr_steer_paddles',pid=1}},true).mesh=='sbr_steer_paddles','Integrated paddles belong to the complete SBR wheel')
assert(s.select({{func='steering',mesh='midsize_badge_steering',pid=0},{func='steering',originalMesh='midsize_steering_wheel',mesh='renamed',pid=1}},true).originalMesh=='midsize_steering_wheel')
''')
game = Path(sys.argv[1]) if len(sys.argv)>1 else Path('G:/SteamLibrary/steamapps/common/BeamNG.drive')
checked = multi = 0
for archive in sorted((game/'content/vehicles').glob('*.zip')):
    with ZipFile(archive) as z:
        for path in z.namelist():
            if not path.endswith('.jbeam'): continue
            text = z.read(path).decode('utf-8-sig')
            if not re.search(r'\[\s*"steering"\s*,',text): continue
            for part in decode_jbeam(text).values():
                if not isinstance(part,dict): continue
                rows = [row for row in part.get('props',[]) if isinstance(row,list) and len(row)>1 and row[0]=='steering' and isinstance(row[1],str)]
                candidates = [row[1] for row in rows if not AUXILIARY.search(row[1])]
                if not candidates: continue
                expected = sorted(candidates,key=lambda m:('_rim' not in m,m))[0]
                props = [{'func':'steering','mesh':row[1],'pid':i} for i,row in enumerate(rows)]
                for order in (props,list(reversed(props))):
                    assert selector.select(table(order),True)['mesh']==expected,(path,expected)
                    assert selector.select(table(order),False)['mesh']==expected
                assert expected in {w['key'] for w in catalog['wheels']}
                checked += 1
                multi += len(rows)>1
assert checked>300 and multi>0,(checked,multi)
for wheel in catalog['wheels']:
    props = [{'func':'steering','mesh':m,'pid':i} for i,m in enumerate(catalog['auxiliaryMeshes'])]
    props.append({'func':'steering','mesh':wheel['key'],'pid':99})
    assert selector.select(table(props),True)['mesh']==wheel['key']
print(f'PASS: {checked} official wheel parts ({multi} with multiple steering props), identical injection/live selection, original mesh IDs and custom/hidden/missing wheels.')
