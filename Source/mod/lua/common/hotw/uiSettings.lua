local M={}
local path='/settings/hotw/interface.json'
local current

local function defaults()
  return {
    visibility={hands=true,arms=true,body=true,upperBody=true,lowerBody=true,head=true,officialDriver=false},
    animation={headMovement=true},
    debug={enabled=false,values=true,targets=true,skeleton=true,wheel=false,mask=false}
  }
end

local function boolean(value,fallback)
  if type(value)=='boolean' then return value end
  return fallback
end

local function validate(value)
  local base=defaults()
  value=type(value)=='table' and value or {}
  local visibility=type(value.visibility)=='table' and value.visibility or {}
  local debug=type(value.debug)=='table' and value.debug or {}
  local animation=type(value.animation)=='table' and value.animation or {}
  local oldBody=boolean(visibility.body,true)
  return {
    visibility={
      hands=boolean(visibility.hands,base.visibility.hands),
      arms=boolean(visibility.arms,base.visibility.arms),
      body=boolean(visibility.body,base.visibility.body),
      upperBody=boolean(visibility.upperBody,oldBody),
      lowerBody=boolean(visibility.lowerBody,oldBody),
      head=boolean(visibility.head,base.visibility.head),
      officialDriver=boolean(visibility.officialDriver,false)
    },
    animation={headMovement=boolean(animation.headMovement,true)},
    debug={
      enabled=boolean(debug.enabled,base.debug.enabled),
      values=boolean(debug.values,base.debug.values),
      targets=boolean(debug.targets,base.debug.targets),
      skeleton=boolean(debug.skeleton,base.debug.skeleton),
      wheel=boolean(debug.wheel,base.debug.wheel),
      mask=boolean(debug.mask,false)
    }
  }
end

local function load()
  if current then return end
  local file=jsonReadFile(path)
  current=validate(type(file)=='table' and file.settings or nil)
end

function M.get()
  load()
  return current
end

function M.state()
  load()
  local result=deepcopy(current)
  result.success=true
  return result
end

function M.apply(value)
  local ok,result=pcall(function()
    current=validate(value)
    FS:directoryCreate('/settings/hotw',true)
    jsonWriteFile(path,{schema=1,settings=current},true)
    local verify=assert(jsonReadFile(path),'Could not save interface settings.')
    assert(verify.schema==1 and verify.settings,'Could not verify interface settings.')
    current=validate(verify.settings)
    return M.state()
  end)
  return ok and result or {success=false,message=tostring(result)}
end

function M.clearSession()
  current=nil
end

M.validate=validate
return M
