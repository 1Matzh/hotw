-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Temporary native output diagnosis. No Windows/display or saved graphics edits.
local M={}
local time,stage=0,0
local result={samples={}}
local requested
local function sample(label)
  local s={label=label,supported=GFXHdr and GFXHdr.getSupported()or false,
    mode=GFXHdr and GFXHdr.getOutputModeName and GFXHdr.getOutputModeName()or 'unavailable',
    preference=settings.getValue('GraphicHDREnabled',false),
    display=settings.getValue('GraphicDisplayDriver'),gpu=settings.getValue('GraphicGPU')}
  result.samples[#result.samples+1]=s
  jsonWriteFile('/settings/hotw_hdr_probe_result.json',result,true)
  return s
end
function M.onUpdate(dt)
  time=time+(dt or 0)
  local ok,err=pcall(function()
    if stage==0 and time>6 then sample('startup');stage=1 end
    if stage==1 and time>16 then
      local s=sample('settled')
      if s.supported and GFXHdr.setRequested and GFXHdr.applyRequested then
        requested=s.mode~='LDR';GFXHdr.setRequested(true);GFXHdr.applyRequested();stage=2
      else stage=3 end
    end
    if stage==2 and time>20 then sample('requested_HDR_runtime');stage=3 end
    if stage==3 and time>23 then
      if requested~=nil then GFXHdr.setRequested(requested);GFXHdr.applyRequested()end
      result.finished=true;sample('restored');stage=4
    end
    if stage==4 and time>25 then shutdown(0);stage=5 end
  end)
  if not ok then result.error=tostring(err);result.finished=true;jsonWriteFile('/settings/hotw_hdr_probe_result.json',result,true);shutdown(1);stage=5 end
end
return M
