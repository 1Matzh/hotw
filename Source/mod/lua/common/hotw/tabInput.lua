-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Temporary native keyboard bindings: CEF does not always receive letter keydown.
local M={}
local map,active,remaining=nil,false,0
local guarded,guards
local guardKey='hotwCalibrationEditing'
local function releaseGuard()
  if guarded then
    for i=#guarded,1,-1 do if guarded[i]==guardKey then table.remove(guarded,i)end end
    guarded=nil
  end
  if guards then guards.removeGuard(guardKey);guards=nil end
end
local function protectEditing(value)
  if not value then releaseGuard();return end
  local entry=extensions and extensions.ui_router and extensions.ui_router.getCurrent()
  if not entry or not entry.resolved then return end
  local list=entry.resolved.exitGuards
  if guarded and list==guarded then return end
  releaseGuard()
  local ok,gm=pcall(require,'ge/extensions/ui/router/managers/guardManager')
  if not ok or not gm then return end
  guards=gm
  guards.addGuard(guardKey,function()
    guihooks.trigger('HotwEditorExitBlocked');return false
  end)
  list=list or {};entry.resolved.exitGuards=list
  list[#list+1]=guardKey;guarded=list
end

local function createMap()
  -- core_input_bindings clears every *ActionMap when rebuilding driving
  -- controls. Like the editor maps, this UI-owned map must survive that pass.
  map=scenetree.findObject('HotwTabsNavigation') or ActionMap('HotwTabsNavigation')
  local context=ActionMapCommandContext()
  context.type=COMMAND_CONTEXT_TLUA
  for _,entry in ipairs({{'q','hotw_tab_previous',-1},{'e','hotw_tab_next',1}}) do
    -- Same binding signature/defaults as core_input_bindings.sendBindingsToGE.
    map:bind('keyboard0',entry[2],entry[1],false,0,0,1,0,3,false,false,false,false,1,50,0,'{}',
      false,'',true,"guihooks.trigger('HotwTabInput',"..entry[3]..")",false,'',-1,false,0,context)
  end
end

function M.setEnabled(value,editing)
  value=value==true
  remaining=(value or editing==true)and 3 or 0
  protectEditing(editing==true)
  if value and not map then createMap() end
  if value~=active then
    if value then map:push() elseif map then map:pop() end
    active=value
  end
  return {success=true,active=active}
end

function M.step(dt)
  if not active and not guarded then return end
  remaining=remaining-math.max(0,dt or 0)
  -- A lost/unloaded UI must never leave Q/E captured during driving.
  if remaining<=0 then M.setEnabled(false) end
end

function M.isEnabled() return active end

return M
