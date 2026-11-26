# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Independent language persistence and wheel-specific, transactional horn calibration."""
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/vendor'))
sys.path.insert(0,str(ROOT/'tools/hub'))
from lupa.luajit21 import LuaRuntime

data=json.loads((ROOT/'tools/hub/languages.json').read_text(encoding='utf-8'))
assert (ROOT/'mod/hotw/languages.json').read_bytes()==(ROOT/'tools/hub/languages.json').read_bytes()
assert len(data['languages'])==13
for entry in data['languages']:
    code=entry['value']
    if code=='en-US':continue
    assert set(data['messages'][code])==set(data['messages']['pt_BR'])
    for english,translated in data['messages'][code].items():
        assert re.findall(r'\{\w+\}',english)==re.findall(r'\{\w+\}',translated),(code,english)
    assert data['messages'][code]['Settings']!='Settings'

lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(ROOT/'mod/lua/common').replace('\\','/'))
def table(value):
    if isinstance(value,dict):return lua.table_from({k:table(v)for k,v in value.items()})
    if isinstance(value,list):return lua.table_from([table(v)for v in value])
    return value
lua.globals().languageCatalog=table(data)
lua.execute('''
function deepcopy(v)if type(v)~='table'then return v end;local r={};for k,x in pairs(v)do r[k]=deepcopy(x)end;return r end
local files={['/hotw/languages.json']=languageCatalog,
 ['/settings/hotw/hands.json']={schema=1,wheels={original={test=42}},shifters={existing={test=1}}}}
local writes,fail=0,false
function jsonReadFile(path)return deepcopy(files[path])end
function jsonWriteFile(path,value)if fail then return false end;writes=writes+1;files[path]=deepcopy(value)end
FS={directoryCreate=function()end,removeFile=function(_,p)files[p]=nil end}
settings={getValue=function(key)if key=='uiLanguage'then return 'ja_JP'end end}
local interface=require('hotw/uiSettings')
assert(interface.state().localization.locale=='ja_JP'and writes==0,'Automatic mod language wrote preferences')
local ui=interface.state();ui.general.language='pt_BR';ui.animation.relaxed=true
assert(interface.apply(ui).success)
interface.clearSession();assert(interface.state().localization.locale=='pt_BR'and interface.get().animation.relaxed,'Mod language/rest pose did not persist')
assert(interface.validate({general={language='invalid'}}).general.language=='auto')
assert(interface.validate({}).general.motionBlurMaskSize==1,'Old settings changed the default mask size')
for _,value in ipairs({0,.049,3,-1,math.huge,0/0})do assert(interface.validate({general={motionBlurMaskSize=value}}).general.motionBlurMaskSize==1)end
for _,value in ipairs({.05,.06,.25,1,2})do assert(interface.validate({general={motionBlurMaskSize=value}}).general.motionBlurMaskSize==value,'Valid mask size rejected')end
local previews=0;package.loaded['hotw/motionBlurMask']={preview=function()previews=previews+1 end}
local options=interface.state();options.general.motionBlurMaskSize=.05
assert(interface.apply(options).success and previews==1,'Changing size did not request a preview')
assert(interface.apply(options).success and previews==1,'Unchanged size restarted the preview')
interface.clearSession();assert(interface.get().general.motionBlurMaskSize==.05,'5% mask size did not persist')
assert(not interface.get().debug.mask and not interface.get().debug.enabled,'Mask preview enabled persistent debug')
local wheel={key='wheel-A',vehicleId=7}
package.loaded['hotw/wheelSettings']={resolve=function()return wheel end,currentKey=function()return wheel and wheel.key end}
local horn=require('hotw/hornSettings')
assert(horn.state().available)
local id=horn.open().session;assert(horn.editing())
local value={position={.02,0,-.03},rotation={0,0,0},gripRotation={5,10,-4}}
assert(horn.preview(id,{horn=value}).success)
assert(horn.setActive(id,false).success and not horn.editing())
assert(horn.setActive(id,true).success and horn.editing())
assert(horn.close(id,false).success and horn.current().position[1]==0,'Cancel did not restore contact')
id=horn.open().session;horn.preview(id,{horn=value})
assert(horn.close(id,true).success)
local doc=files['/settings/hotw/hands.json']
assert(doc.horns['wheel-A'].position[1]==.02 and doc.wheels.original.test==42 and doc.shifters.existing.test==1,'Horn save overwrote hands/shifter settings')
horn.detach();require('hotw/calibrationFiles').clear();assert(horn.state().hasSavedConfiguration and horn.current().position[3]==-.03)
assert(not horn.preview(id,{horn=value}).success,'Stale horn editor accepted')
id=horn.open().session;assert(horn.reset(id).success);horn.close(id,false)
assert(horn.current().position[1]==.02,'Reset/cancel lost saved contact')
id=horn.open().session;fail=true;assert(not horn.close(id,true).success and horn.editing());fail=false;horn.close(id,false)
wheel={key='wheel-B',vehicleId=7};assert(horn.state().available and horn.current().position[1]==0,'Horn pose leaked to another wheel')
wheel=nil;assert(not horn.state().available and not horn.editing())
''')
print('PASS: 13 languages, placeholder parity, independent mod/game settings, saved preferences, horn preview/cancel/reset/save, mesh isolation and preservation of hand/shifter settings.')
