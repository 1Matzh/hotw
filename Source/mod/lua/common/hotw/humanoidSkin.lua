-- Hands on the Wheel (HOTW). Copyright (c) 2026 1Matzh. All rights reserved.
-- See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
-- Shared deformation skeleton; motion controls are an independent contract.
local M={}
local m=require('hotw/clipIK').rigMath
local adapter=require('hotw/humanoidRig')
local data
local function load()data=data or assert(jsonReadFile('/hotw/humanoid/rig.json'),'Missing shared HOTW humanoid');return data end
function M.contacts(_,contacts)
 local d=load();local result={}
 for _,side in ipairs({'L','R'})do
  local foot;for _,b in ipairs(d.nodes)do if b.name=='foot.'..side then foot=b;break end end
  local rotation=m.mul(m.inverse(d.calibration[side:lower()].sourceFootRotation),m.rot(foot.bind))
  result[side]={};for k,v in pairs(contacts[side])do result[side][k]=v end
  for _,field in ipairs({'position','heel','forward','up'})do if contacts[side][field]then result[side][field]=m.apply(rotation,contacts[side][field])end end
 end
 return result
end
function M.prepare(spec,character)
 local state=adapter.prepare(spec,load());state.character=character;state.kind='hotw-humanoid-v4';return state
end
function M.pose(spec,source)return adapter.pose(spec,source)end
function M.factors(spec)
 local state=assert(spec.skin);if state.factors then return state.factors end
 local d,s=state.data,state.sizes;local pivot=m.pos(state.controlRest['c_root_master.x'])
 local factors={sizes=s,nodes=d.nodes,before={},after={}}
 for i,b in ipairs(d.nodes)do
  local side=b.name:match('%.([LR])$');local hand=side and state.names['hand.'..side];local foot=side and state.names['foot.'..side]
  local isHand=side and(b.name:match('^hand%.')or b.name:match('^thumb')or b.name:match('^index')or b.name:match('^middle')or b.name:match('^ring')or b.name:match('^pinky'))
  local isFoot=side and(b.name:match('^foot%.')or b.name:match('^toe%.'))
  local p=m.pos(b.bind);local anchor=isHand and m.pos(d.nodes[hand].bind)or isFoot and m.pos(d.nodes[foot].bind)
  local amount=isHand and s.hands or isFoot and s.feet or s.body
  if anchor then p=m.add(m.add(pivot,m.scale(m.sub(anchor,pivot),s.body)),m.scale(m.sub(p,anchor),amount))else p=m.add(pivot,m.scale(m.sub(p,pivot),s.body))end
  factors[b.id]=amount;factors.before[i]=b.bind;factors.after[i]=m.matrix(m.rot(b.bind),p)
 end
 state.factors=factors;return factors
end
return M
