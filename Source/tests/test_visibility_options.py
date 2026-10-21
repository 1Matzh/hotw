"""Old visibility preferences migrate; new controls affect independent meshes."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(ROOT/'mod/lua/common').replace('\\','/'))
lua.execute('''
local ui=require('hotw/uiSettings')
for _,old in ipairs({true,false}) do
 local s=ui.validate({visibility={body=old}})
 assert(s.visibility.upperBody==old and s.visibility.lowerBody==old,'Legacy body choice lost')
 assert(s.animation.headMovement==true and s.visibility.officialDriver==false)
end
local s=ui.validate({visibility={body=false,upperBody=true,lowerBody=false,officialDriver=true},animation={headMovement=false}})
assert(s.visibility.upperBody and not s.visibility.lowerBody and s.visibility.officialDriver and not s.animation.headMovement)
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
