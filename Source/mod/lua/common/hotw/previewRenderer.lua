-- Native vehicle prop: engine follows cabin nodes; Lua controls visibility only.
local M={}
local owner,pid
local stats={backend='vehicle prop',pose='neutral'}
local meshName='hotw_arms_prop'
function M.hide()
  if owner and pid then
    local vehicle=be:getObjectByID(owner)
    local prop=vehicle and vehicle:getProp(pid)
    if prop then prop:setVisible(false) end
  end
end
function M.clear() M.hide(); owner,pid=nil,nil end
M.reset=M.clear
function M.load() M.clear() end
function M.inject(_,objID,vehicle)
  if not vehicle.props then return end
  local wheel,nextId=nil,0
  for key,p in pairs(vehicle.props) do
    if p.mesh==meshName then return end
    if type(key)=='number' then nextId=math.max(nextId,key+1) end
    if p.func=='steering' and (p.mesh=='pickup_steeringwheel' or p.mesh=='pickup_steeringwheel_airbag') then
      if wheel then return end
      wheel=p
    end
  end
  if not wheel then return end
  local p=deepcopy(wheel)
  p.mesh=meshName; p.originalMesh=nil; p.pid=nil; p.slotID=nil; p.cid=nextId
  p.func='hotw_neutral'; p.rotation={x=0,y=0,z=0}
  p.min=0; p.max=0; p.offset=0; p.multiplier=0
  vehicle.props[nextId]=p
  vehicle.directoriesLoaded=vehicle.directoriesLoaded or {}
  table.insert(vehicle.directoriesLoaded,'/hotw/')
  loadJsonMaterialsFile('/hotw/main.materials.json')
end
function M.draw(vehicle,data,rotation,center,profile,visible)
  local current=vehicle:getID()
  if current~=owner then M.clear() end
  owner=current
  pid=nil
  for _,p in pairs(data.props or {}) do
    if (p.originalMesh or p.mesh)==meshName then pid=p.pid; break end
  end
  if not pid then
    stats.drawing=false; stats.status='Reload the vehicle to attach the arms prop.'
    return
  end
  local prop=vehicle:getProp(pid)
  if prop then prop:setVisible(visible==true) end
  stats.drawing=visible==true and prop~=nil
  stats.status='Attached to cabin nodes'
end
function M.diagnostics() return stats end
return M
