# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Old visibility preferences migrate; new controls affect independent meshes."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(ROOT/'mod/lua/common').replace('\\','/'))
lua.execute('''
local file,writes=nil,0
deepcopy=function(v)if type(v)~='table'then return v end;local o={};for k,x in pairs(v)do o[k]=deepcopy(x)end;return o end
jsonReadFile=function(path)
 if path=='/hotw/languages.json' then return {languages={},messages={}} end
 return deepcopy(file)
end
jsonWriteFile=function(_,v)file=deepcopy(v);writes=writes+1 end
FS={directoryCreate=function()end}
local ui=require('hotw/uiSettings')
assert(ui.validate({}).general.enabled,'Old preferences disabled the mod')
assert(not ui.validate({}).general.limitLimbStretch,'Natural reach must default off')
assert(ui.validate({}).animation.eyes,'Old preferences must retain eye animation')
assert(ui.validate({}).animation.horn,'Old preferences must enable horn animation')
assert(ui.validate({}).animation.headView,'First-person follow must start enabled')
assert(ui.get().animation.cameraAtHead==false,'The head-mounted camera must start disabled')
assert(ui.validate({animation={cameraAtHead='invalid'}}).animation.cameraAtHead==false,'Invalid camera anchor must use the off default')
assert(ui.validate({animation={headMovement=false}}).animation.headView,'Camera follow disabled first-person default')
assert(ui.validate({animation={headView='invalid'}}).animation.headView,'Invalid first-person setting did not use default');assert(not ui.validate({animation={headView=false}}).animation.headView,'Explicit first-person opt-out was lost')
assert(not ui.validate({animation={horn=false}}).animation.horn,'Horn opt-out ignored')
assert(ui.validate({animation={eyes='false'}}).animation.eyes,'Invalid eye preference must use default')
local off=ui.validate({general={enabled=false,limitLimbStretch=false}})
assert(not off.general.enabled,'Explicit mod opt-out was ignored')
assert(not off.general.limitLimbStretch,'Natural reach opt-out was ignored')
for _,old in ipairs({true,false}) do
 local s=ui.validate({visibility={body=old}})
 assert(s.visibility.upperBody==old and s.visibility.lowerBody==old,'Legacy body choice lost')
 assert(s.animation.headMovement==false and s.visibility.officialDriver==nil)
 assert(s.animation.headStraight and s.animation.steering and s.animation.pedals and s.animation.shifting)
 assert(s.animation.headTilt==0,'Legacy posture must remain the default')
end
local s=ui.validate({visibility={body=false,upperBody=true,lowerBody=false,officialDriver=true},animation={headMovement=false}})
assert(s.visibility.upperBody and not s.visibility.lowerBody and s.visibility.officialDriver==nil and not s.animation.headMovement)
assert(ui.validate({animation={headStraight=true,headMovement=true}}).animation.headMovement,'Straight and camera follow must coexist')
local prefs={eyes=false,headStraight=false,headMovement=false,steering=false,pedals=false,shifting=false,headTilt=-18}
local custom=ui.validate({animation=prefs}).animation
for k,v in pairs(prefs)do assert(custom[k]==v,'Animation option lost: '..k)end
for _,bad in ipairs({-math.huge,math.huge,0/0,'25',{},true})do
 local clean=ui.validate({animation={headTilt=bad}}).animation
 assert(clean.headTilt==0,'Invalid animation number accepted')
end
assert(ui.validate({animation={legExtension=.8}}).animation.legExtension==nil,'Global leg extension remains active')
local settings=ui.state();settings.animation.eyes=false;settings.animation.headView=true;settings.animation.cameraAtHead=true;assert(ui.apply(settings).success)
ui.clearSession();assert(not ui.get().animation.eyes,'Eye animation opt-out was not retained')
assert(ui.get().animation.headView and not ui.get().animation.headMovement,'Independent first-person choice did not persist')
assert(ui.get().animation.cameraAtHead==true,'The off default overwrote a saved camera anchor')
settings=ui.state();settings.animation.headView=false;assert(ui.apply(settings).success)
ui.clearSession();assert(not ui.get().animation.headView,'New default overwrote explicit saved opt-out')

''')
source=(ROOT/'mod/lua/common/hotw/fullBodyRenderer.lua').read_text(encoding='utf-8')
visibility=source[source.index('local function visibility('):source.index('local function transform(')]
lua.execute('''
local meshList={{name='rig_hotw_upperbody_test0'},{name='rig_hotw_lowerbody_test0'},{name='rig_hotw_gloves_R0'},{name='rig_hotw_neck_cover0'}}
local visibilityKey;local hidden={};local obj={setMeshHidden=function(_,name,value)hidden[name]=value end}
'''+visibility+'''
local prefs={upperBody=false,lowerBody=true,hands=true,head=false,arms=false}
visibility(prefs,true)
assert(hidden.rig_hotw_upperbody_test0 and not hidden.rig_hotw_lowerbody_test0 and not hidden.rig_hotw_gloves_R0 and hidden.rig_hotw_neck_cover0)
prefs.upperBody=true;prefs.lowerBody=false;visibility(prefs,true)
assert(not hidden.rig_hotw_upperbody_test0 and hidden.rig_hotw_lowerbody_test0 and not hidden.rig_hotw_neck_cover0)
''')
print('PASS: legacy visibility migration and independent torso/legs/gloves/head animation preferences')
