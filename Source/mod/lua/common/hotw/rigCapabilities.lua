-- Read-only binding inspection. A function lookup is not proof of working skinning.
local M={}
local done=false
local path='/settings/hotw_rig_capabilities.json'
local names={
  'getShapeInstance','getTSShape','getShape','getNodeCount','getNodeName',
  'getNodeTransform','setNodeTransform','getNodeTransforms','setNodeTransforms',
  'getBoneCount','getBoneTransform','setBoneTransform','setBoneTransforms',
  'playThread','setThreadPosition','setThreadTimeScale','setSequence',
  'mountObject','unmountObject','setBaseRotation','setVisible','getLiveTransformWorld'
}
local function inspect(object)
  local result={objectType=type(object),lookups={},metatableKeys={}}
  for _,name in ipairs(names) do
    local ok,value=pcall(function() return object[name] end)
    result.lookups[name]=ok and type(value) or 'lookup error'
  end
  local ok,meta=pcall(getmetatable,object)
  if ok and type(meta)=='table' then
    for k,v in pairs(meta) do
      result.metatableKeys[tostring(k)]=type(v)
      if k=='__index' and type(v)=='table' then
        result.indexKeys={}
        for name,entry in pairs(v) do result.indexKeys[tostring(name)]=type(entry) end
      end
    end
  end
  return result
end
function M.capture(vehicle,prop)
  if done then return end
  done=true -- Do not repeat failed inspection every render frame.
  local ok,err=pcall(function()
    local report={schema=1,vehicleId=vehicle:getID(),
      note='Binding lookup only; no bone or animation mutators were called.',
      vehicle=inspect(vehicle),prop=inspect(prop)}
    jsonWriteFile(path,report,true)
    assert(jsonReadFile(path),'Could not read back capability report')
  end)
  log(ok and 'I' or 'W','hotw',ok and ('Rig binding report: '..path) or tostring(err))
end
return M
