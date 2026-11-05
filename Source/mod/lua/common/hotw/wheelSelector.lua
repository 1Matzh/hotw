-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- A steering signal also animates shafts, paddles, badges and buttons.
-- Use one selection rule before prop injection and in both menu/render paths.
local M={}
local known,auxiliary
local cached=setmetatable({},{__mode='k'})
local function load()
  if known then return end
  known={}; auxiliary={}
  local catalog=jsonReadFile('/hotw/wheelCatalog.json') or {}
  for _,entry in ipairs(catalog.wheels or {}) do known[entry.key]=true end
  for _,mesh in ipairs(catalog.auxiliaryMeshes or {}) do auxiliary[mesh]=true end
end
function M.score(p)
  load()
  if p.hotwPaddleSide then return nil end
  local mesh=p.hotwPaddleSource or p.originalMesh or p.mesh
  if p.func~='steering' or p.disabled or p.hidden or type(mesh)~='string' or mesh=='' then return nil end
  if known[mesh] or p.hotwPaddleSource then return 100+(mesh:find('_rim',1,true) and 1 or 0) end
  local name=mesh:lower()
  if auxiliary[mesh] then return nil end
  -- SBR-style names describe a complete wheel with integrated paddles.
  if name:match('_steer_paddles$') then return 50 end
  for _,word in ipairs({'paddle','shaft','column','steerwheel_hub','steeringrod','steering_rod','steering_joint','_logo','_badge','_buttons','_trim'}) do
    if name:find(word,1,true) then return nil end
  end
  if name:match('_base$') then return nil end
  return (name:find('steer',1,true) or name:find('wheel',1,true)) and 50 or 1
end
function M.select(props,requirePid)
  local previous=requirePid and props and cached[props]
  if previous and props[previous.key]==previous.prop and previous.prop.pid~=nil and M.score(previous.prop)then return previous.prop end
  local found,best,identity
  local selected
  for key,p in pairs(props or {}) do
    local score=M.score(p)
    if score and (not requirePid or p.pid~=nil) then
      -- Stable across table iteration order; stock split rims take precedence.
      local id=tostring(p.hotwPaddleSource or p.originalMesh or p.mesh)..':'..tostring(p.pid or p.cid or '')
      if not found or score>best or (score==best and id<identity) then found,best,identity,selected=p,score,id,key end
    end
  end
  if requirePid and props then cached[props]=found and {prop=found,key=selected}or nil end
  return found
end
return M
