-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local socket
local jobs,serial={},0
local address,port='127.0.0.1',48721
local unavailable='Start the HOTW Character Catalog helper for your BeamNG user folder, then try again.'
local operations={catalog={'GET','/catalog'},portrait={'GET','/thumbnail/'},install={'POST','/characters/'},uninstall={'DELETE','/characters/'}}

local function failure(message)return {success=false,message=message}end
local function finish(id,result)
  jobs[id].connection:close()
  jobs[id]=nil
  return result
end

function M.clear()
  for id in pairs(jobs) do finish(id) end
end

function M.start(operation,character)
  local target=operations[operation]
  if not target then return failure('Unknown character catalog operation.') end
  local path=target[2]
  if operation~='catalog' then
    if type(character)~='string' or #character>40 or character=='default' or not character:match('^[a-z0-9][a-z0-9_%-]*$') then
      return failure('Invalid character identifier.')
    end
    path=path..character
  end
  local sessionPath='/hotw/character-catalog-session.json'
  local session=FS:fileExists(sessionPath) and jsonReadFile(sessionPath)
  local token=type(session)=='table' and session.token
  if type(token)~='string' or #token~=64 or not token:match('^[0-9a-f]+$') then return failure(unavailable) end

  socket=socket or require('socket')
  local now,count=socket.gettime(),0
  for id,job in pairs(jobs) do
    if job.deadline<now then finish(id) else count=count+1 end
  end
  if count>=10 then return failure('The character catalog is busy. Please try again.') end
  local connection=socket.tcp()
  if not connection then return failure(unavailable) end
  connection:settimeout(0)
  local connected,err=connection:connect(address,port)
  if not connected and err~='timeout' and err~='Operation already in progress' then
    connection:close()
    return failure(unavailable)
  end
  serial=serial+1
  jobs[serial]={connection=connection,connected=connected,connectBy=now+2,deadline=now+240,operation=operation,
    request=target[1]..' '..path..' HTTP/1.0\r\nHost: '..address..':'..port..'\r\nX-HOTW-Session: '..token..'\r\nContent-Length: 0\r\n\r\n',
    offset=1,chunks={},size=0}
  return {success=true,job=serial}
end

local function response(job)
  local data=table.concat(job.chunks)
  local _,bodyStart=data:find('\r\n\r\n',1,true)
  local status=tonumber(data:match('^HTTP/1%.[01] (%d%d%d) '))
  if not bodyStart or not status then return failure('Invalid response from the character catalog.') end
  local size=tonumber(data:sub(1,bodyStart):lower():match('\r\ncontent%-length: (%d+)'))
  if size~=#data-bodyStart then return failure('The character catalog response was incomplete.') end
  local body=data:sub(bodyStart+1)
  if status==403 then return failure(unavailable) end
  if status==200 and job.operation=='portrait' then
    return {success=true,value='data:image/png;base64,'..require('mime').b64(body)}
  end
  local ok,decoded=pcall(jsonDecode,body)
  if status~=200 then return failure(ok and type(decoded)=='table' and decoded.message or 'The character catalog request failed.') end
  if not ok or type(decoded)~='table' then return failure('Invalid character catalog data.') end
  return {success=true,value=decoded}
end

function M.poll(id)
  local job=jobs[id]
  if not job then return failure('The character catalog request expired.') end
  local now=socket.gettime()
  if now>job.deadline then return finish(id,failure('The character catalog request timed out.')) end
  local connection=job.connection
  if not job.connected then
    if now>job.connectBy then return finish(id,failure(unavailable)) end
    job.connected=connection:getpeername()
    if not job.connected then return {pending=true} end
  end
  if job.request then
    local sent,err,last=connection:send(job.request,job.offset)
    if not sent then
      if err~='timeout' then return finish(id,failure(unavailable)) end
      job.offset=(last or job.offset-1)+1
      return {pending=true}
    end
    job.request=nil
  end
  local data,err,partial=connection:receive(65536)
  local chunk=data or partial or ''
  if #chunk>0 then
    job.size=job.size+#chunk
    if job.size>2*1024*1024 then return finish(id,failure('The character catalog response is too large.')) end
    job.chunks[#job.chunks+1]=chunk
  end
  if err=='closed' then return finish(id,response(job)) end
  if err and err~='timeout' then return finish(id,failure(unavailable)) end
  return {pending=true}
end

return M
