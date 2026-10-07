local M={}
local elapsed,notified=0,false
local message='Motion blur can blur the driver\'s hands and arms while driving. For the best results, disable Motion Blur or lower its strength in Options > Graphics.'
function M.state()
  local strength=tonumber(settings.getValue('PostFXMotionBlurStrength')) or .3
  return {enabled=settings.getValue('PostFXMotionBlurEnabled')==true and strength>0,strength=strength,message=message}
end
function M.update(dt,driverVisible)
  elapsed=elapsed+(dt or 0)
  if elapsed<1 then return end
  elapsed=0
  local state=M.state()
  if not state.enabled then notified=false;return end
  if notified or not driverVisible then return end
  guihooks.trigger('toastrMsg',{label='hotw-motion-blur',type='warning',title='Hands on the Wheel: Warnings',msg=message,config={timeOut=12000,closeButton=true}})
  notified=true
end
function M.clearSession() elapsed=0;notified=false end
return M
