# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Exercise canonical wheel frames using the game's own vector/quaternion math."""
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime

mathlib=Path(sys.argv[1]) if len(sys.argv)>1 else Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/lua/common/mathlib.lua')
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute(mathlib.read_text())
lua.globals().frame=lua.execute((root/'mod/lua/common/hotw/wheelFrame.lua').read_text())
lua.execute('''
for _,chassis in ipairs({quatFromEuler(0,0,0),quatFromEuler(.4,-.3,1.2),quatFromEuler(1.7,.8,-2)}) do
  local vehicle={getDirectionVector=function() return chassis*vec3(0,-1,0) end,
    getDirectionVectorUp=function() return chassis*vec3(0,0,1) end}
  -- BeamNG's quaternion-vector multiplication uses the inverse convention:
  -- in a*b, vectors see a first, then b.
  local desired=quatFromEuler(.3,0,0)*chassis
  local normal=desired*vec3(0,1,0)
  for _,authored in ipairs({quatFromEuler(0,0,0),quatFromEuler(math.pi/2,0,0),
      quatFromEuler(0,0,math.pi/2),quatFromEuler(.2,.7,1.1)}) do
    local neutral=authored*desired
    local spin=authored:inversed()*vec3(0,1,0)
    for _,sign in ipairs({1,-1}) do
      local actual=frame.rotation(vehicle,neutral,spin*sign)
      for _,axis in ipairs({vec3(1,0,0),vec3(0,1,0),vec3(0,0,1)}) do
        assert((actual*axis-desired*axis):length()<1e-6,'Mesh basis changed driver orientation')
      end
      assert((actual*vec3(0,1,0)):dot(normal)>.999999)
    end
  end
end

-- Capture the canonical up vector at rest, then let the column follow an
-- independently suspended cab. Grip coordinates must not change with chassis
-- roll, arbitrary authored mesh axes, or cab pitch/roll.
for _,authored in ipairs({quatFromEuler(0,0,0),quatFromEuler(.2,.7,1.1)}) do
 local cab=quatFromEuler(.3,0,0)
 local initial=authored*cab
 local spin=authored:inversed()*vec3(0,1,0)
 local vehicle={getDirectionVector=function() return vec3(0,-1,0) end,getDirectionVectorUp=function() return vec3(0,0,1) end}
 local localUp=initial:inversed()*vehicle:getDirectionVectorUp()
 local baseline=frame.rotation(vehicle,initial,spin,localUp)
 local grip=vec3(.19,.01,-.04)
 local localGrip=initial:inversed()*(baseline*grip)
 for i=1,90 do
   cab=quatFromEuler(.3+.1*math.sin(i),.08*math.cos(i),.01*i)
   local neutral=authored*cab
   local actual=frame.rotation(vehicle,neutral,spin,localUp)
   assert((neutral:inversed()*(actual*grip)-localGrip):length()<1e-6,'Grip shook relative to a suspended column')
 end
end
''')
print('PASS: mesh axes/sign normalization and stable wheel-local grips through independent cab pitch/roll.')
