-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Contributions to HOTW are allowed under the HOTW Code Use and Contribution License.
-- See LICENSE or the packaged hotw/code-license.txt for the full terms.
local M={}
local m=require('hotw/clipIK').rigMath
function M.prepare(character)
  local spec=require('hotw/fullBodyRig').prepare(assert(readFile('/hotw/motion/driver.dae')),character.feet,nil,character.id,character.originalSkin)
  local clip=require('hotw/passengerAnimation').load()
  local pose={}
  for i,b in ipairs(spec.nodes)do
    local source=clip.base[b.name]or spec.rest[i];pose[i]={}
    for n=1,16 do pose[i][n]=source[n]end
  end
  -- Feet stay on the driver's original rest pose, independent of live pedals.
  for _,leg in pairs(spec.legs)do for _,i in ipairs({leg.hip,leg.knee,leg.ankle,leg.toe})do pose[i]=spec.rest[i]end end
  require('hotw/eyeLook').attach(spec,pose)
  local locals={}
  for i,b in ipairs(spec.nodes)do locals[i]=b.parent>0 and m.relative(pose[b.parent],pose[i])or pose[i]end
  return spec,locals,pose
end
return M
