# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Interior visibility uses the camera mode shipped by Enhanced Interior Camera."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
source=(root/'mod/lua/common/hotw/fullBodyRenderer.lua').read_text()
visibility=source[source.index('local function visibility('):source.index('local function transform(')]
lua.execute('''
local meshes={'rig_hotw_gloves_0','rig_hotw_sleeves_0','rig_hotw_head_0','rig_hotw_neck_0','rig_hotw_collar_0','rig_hotw_neck_cover','rig_hotw_body'}
local meshList={};for _,name in ipairs(meshes) do meshList[#meshList+1]={name=name} end
local visibilityKey;local hidden={};local obj={setMeshHidden=function(_,name,value) hidden[name]=value end}
'''+visibility+'''
local policy=require('hotw/cameraPolicy')
local preferences={hands=true,arms=true,body=true,head=true}
for _,camera in ipairs({'driver','enhanceddriver','occupant.FL','occupant.FR','orbit','free','chase','onboard','topDown','other_mod_camera','occupantPreview'}) do
  core_camera={getActiveCamName=function() return camera end}
  local interior=policy.isInterior();visibility(preferences,interior)
  assert(interior==(camera=='driver' or camera=='enhanceddriver' or camera:find('^occupant%.')~=nil))
  assert(hidden.rig_hotw_head_0==interior and hidden.rig_hotw_neck_0==interior and hidden.rig_hotw_collar_0==interior)
  assert(hidden.rig_hotw_neck_cover==not interior)
  assert(not hidden.rig_hotw_body and not hidden.rig_hotw_gloves_0 and not hidden.rig_hotw_sleeves_0)
end
preferences.head=false;visibility(preferences,false);assert(hidden.rig_hotw_head_0)
''')
print('PASS: normal/enhanced interior hide head, neck and collar, close the torso, and preserve limbs; external cameras and manual visibility remain correct.')
