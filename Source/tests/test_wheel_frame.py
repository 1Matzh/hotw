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
''')
print('PASS: wheel frame ignores mesh axes, +/-spin and 90-degree authored roll on upright, banked and rolled vehicles.')
