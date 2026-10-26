-- Temporary native keyboard bindings: CEF does not always receive letter keydown.
local M={}
local map,active,remaining=nil,false,0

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

function M.setEnabled(value)
  value=value==true
  remaining=value and 3 or 0
  if value and not map then createMap() end
  if value~=active then
    if value then map:push() elseif map then map:pop() end
    active=value
  end
  return {success=true,active=active}
end

function M.step(dt)
  if not active then return end
  remaining=remaining-math.max(0,dt or 0)
  -- A lost/unloaded UI must never leave Q/E captured during driving.
  if remaining<=0 then M.setEnabled(false) end
end

function M.isEnabled() return active end

return M
