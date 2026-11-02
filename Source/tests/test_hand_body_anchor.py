# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Body placement must not move the wheel-space frame used by hands/editor."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime

lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute(Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/lua/common/mathlib.lua').read_text())
lua.globals().commonPath = str(root / 'mod/lua/common').replace('\\', '/')
lua.execute('''
package.path=commonPath..'/?.lua;'..package.path
function MatrixF()
  local c={[0]=vec3(1,0,0),vec3(0,1,0),vec3(0,0,1),vec3(0,0,0)}
  local a={}
  function a:getColumn(i) return c[i] end
  function a:setColumn(i,v) c[i]=vec3(v) end
  function a:toQuatF() return quatFromDir(c[1],c[2]) end
  function a:setFromEuler(v)
    local q=quatFromEuler(v.x,v.y,v.z)
    for i=0,2 do local axis=vec3(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0);c[i]=q*axis end
  end
  function a:mul(b)
    local out=MatrixF()
    for i=0,3 do
      local v=b:getColumn(i)
      out:setColumn(i,c[0]*v.x+c[1]*v.y+c[2]*v.z+(i==3 and c[3] or vec3(0,0,0)))
    end
    return out
  end
  return a
end
package.loaded['hotw/uiSettings']={get=function() return {visibility={hands=true,arms=true}} end}
function jsonReadFile() return {neutral_frame=50,frame_count=100} end
local rotation=quatFromEuler(.2,-.35,.7)
package.loaded['hotw/wheelFrame']={rotation=function() return rotation end}
local wheelOffset=vec3(.3,-.8,.9)
local vehicle={getPosition=function() return vec3(100,-200,50) end}
local prop={getLiveTransformWorld=function()
  local a=MatrixF()
  for i=0,2 do a:setColumn(i,rotation*vec3(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0)) end
  a:setColumn(3,wheelOffset);return a
end}
local actor=require('hotw/animatedActor')
actor.fullBodyActive=true
for _,spin in ipairs({false,true}) do
  for _,body in ipairs({
    {position={0,0,0},rotation={0,0,0}},
    {position={.2,-.15,.12},rotation={0,0,0}},
    {position={-.1,.2,-.08},rotation={15,-20,25}}
  }) do
    for _,angle in ipairs({0,65,-130,270,720}) do
      actor.draw(vehicle,prop,nil,nil,true,{value=angle},body,spin and {0,1,0} or nil)
      local frame=actor.getFrame()
      assert((frame.origin-(vehicle:getPosition()+wheelOffset)):length()<1e-7,'Body adjustment moved the hand contact frame')
      for _,axis in ipairs({vec3(1,0,0),vec3(0,1,0),vec3(0,0,1)}) do
        assert((frame.rotation*axis-rotation*axis):length()<1e-7,'Body adjustment rotated the hand contact frame')
      end
      assert(frame.steeringAngle==angle)
    end
  end
end
-- The hand frame still follows a physically displaced wheel after an impact.
wheelOffset=wheelOffset+vec3(.15,-.2,.1)
rotation=quatFromEuler(-.4,.2,1)
actor.draw(vehicle,prop,nil,nil,true,{value=45},{position={.2,0,0},rotation={0,20,0}},{0,1,0})
assert((actor.getFrame().origin-(vehicle:getPosition()+wheelOffset)):length()<1e-7)
''')
print('PASS: wheel-space hand/editor frame ignores body translation/rotation, preserves steering and follows displaced wheels.')
