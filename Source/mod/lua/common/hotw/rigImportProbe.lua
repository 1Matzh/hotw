-- Import the exported rig using the engine's shape editor backend once per load.
local M={}
local pending=true
local preview
function M.update()
  if not pending then return end
  pending=false
  local report={schema=1,asset='/hotw/rigged/driver.dae'}
  local ok,err=pcall(function()
    loadJsonMaterialsFile('/hotw/main.materials.json')
    preview=ShapePreview()
    preview:setObjectModel(report.asset)
    report.shape=preview:getTSShapeInfo()
    report.nodes=preview:getNodes()
    report.sequenceSelectionExposed=type(preview.setActiveThreadSequence)=='function'
    report.methods={}
    for _,name in ipairs({'setNodeTransform','setNodeTransforms','setBoneTransform','setActiveThreadSequence','setThreadPosition','getTSShapeInfo'}) do
      local success,value=pcall(function() return preview[name] end)
      report.methods[name]=success and type(value) or 'lookup error'
    end
    assert(report.shape,'Engine returned no imported shape')
  end)
  report.importSucceeded=ok
  if not ok then report.error=tostring(err) end
  jsonWriteFile('/settings/hotw_rig_import.json',report,true)
  log(ok and 'I' or 'E','hotw','Rig import inspection: '..tostring(ok)..' '..tostring(err or ''))
  preview=nil
  require('hotw/animatedActor').probe()
end
return M
