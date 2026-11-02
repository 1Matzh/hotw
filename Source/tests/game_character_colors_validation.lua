-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local request,elapsed,stage,at=nil,0,0,0
local report={finished=false,success=false,checks={}}
local colors,builds,settingsBefore
local function nextStage(n) stage=n;at=elapsed end
local function body() return require('hotw/fullBodyRenderer').diagnostics() end
local function checkMaps(id,group,changed)
  local entries=jsonReadFile('/hotw/characterColors.json').characters[id]
  local count=0
  for _,entry in ipairs(entries) do if entry.group==group then
    local path=scenetree.findObject(entry.material):getField(entry.field or 'diffuseMap',0)
    if changed then
      assert(path:find('/temp/hotw/appearance/',1,true)==1 and FS:fileExists(path),'Tinted material missing: '..entry.material)
      local original,output=GBitmap(),GBitmap();assert(original:loadFile(entry.source) and output:loadFile(path))
      local a,b=ColorI(0,0,0,0),ColorI(0,0,0,0)
      local x,y=math.floor(original:getWidth()/2),math.floor(original:getHeight()/2)
      assert(original:getColor(x,y,a) and output:getColor(x,y,b))
      local r,g,blue=require('hotw/colorMath').pixel(a.r,a.g,a.b,colors.state().values[group])
      assert(b.r==r and b.g==g and b.b==blue and b.a==a.a,'Native bitmap colors or alpha differ from the requested transform')
    else assert(path==entry.map,'Other color domain changed: '..entry.material..' '..path) end
    count=count+1
  end end
  assert(count>0);report.checks[#report.checks+1]={id=id,group=group,changed=changed,count=count}
end
local function healthy()
  assert(not colors.state().error,colors.state().error)
  assert(body().drawing and body().actorCount==1,'Character disappeared')
  assert(body().builds==builds,'Changing color rebuilt the model')
  for _,side in ipairs({'L','R'}) do
    local text,expected=require('hotw/fullBodyRenderer').getNativeFoot(side);local n={}
    for v in text:gmatch('%S+') do n[#n+1]=assert(tonumber(v)) end
    assert(#n==7 and (vec3(n[1],n[2],n[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Color change affected native foot pose')
  end
  for path,text in pairs(settingsBefore) do assert(readFile(path)==text,'Color change rewrote '..path) end
end
function M.onExtensionLoaded()
  local path='/settings/hotw_hand_anchor_request.json'
  request=jsonReadFile(path);FS:removeFile(path)
  if not request or request.expires<os.time() then request=nil;return end
  local file=jsonReadFile('/settings/hotw/character.json') or {};file.colors={};file.metadata='preserve'
  jsonWriteFile('/settings/hotw/character.json',file,true)
  assert(require('hotw/characters').select('default').success)
  colors=require('hotw/characterColors')
  settingsBefore={}
  for _,p in ipairs({'/settings/hotw/body.json','/settings/hotw/hands.json','/settings/hotw/feet.json','/settings/hotw/interface.json'}) do
    if FS:fileExists(p) then settingsBefore[p]=readFile(p) end
  end
end
function M.uiResult(value) report.ui=value end
function M.onUpdate(dt)
  if not request or report.finished then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
    elseif stage==1 and elapsed-at>18 and be:getPlayerVehicle(0) then core_vehicles.replaceVehicle('scintilla',{});nextStage(2)
    elseif stage==2 and elapsed-at>12 and body().drawing then
      builds=body().builds
      assert(colors.apply('clothing',{hue=210,strength=.6,lightness=.05,mode='colorize'}).success);nextStage(3)
    elseif stage==3 and not colors.busy() then
      healthy();checkMaps('default','clothing',true);checkMaps('default','skin',false)
      assert(colors.apply('skin',{hue=30,strength=.4,lightness=0,mode='hue'}).success);nextStage(4)
    elseif stage==4 and not colors.busy() then
      healthy();checkMaps('default','clothing',true);checkMaps('default','skin',true)
      assert(colors.apply('clothing',require('hotw/colorMath').original()).success);nextStage(5)
    elseif stage==5 and not colors.busy() then
      healthy();checkMaps('default','clothing',false);checkMaps('default','skin',true)
      assert(require('hotw/characters').select('brian').success);nextStage(6)
    elseif stage==6 and elapsed-at>4 then
      builds=body().builds
      assert(colors.apply('clothing',{hue=120,strength=.8,lightness=0,mode='hue'}).success);nextStage(7)
    elseif stage==7 and not colors.busy() then
      healthy();checkMaps('brian','clothing',true);checkMaps('brian','skin',false)
      local file=jsonReadFile('/settings/hotw/character.json')
      assert(file.colors.default.skin.strength==.4 and file.metadata=='preserve','Selection erased another character color or metadata')
      colors.detach();package.loaded['hotw/characterColors']=nil;colors=require('hotw/characterColors')
      colors.attach(require('hotw/characters').current());nextStage(8)
    elseif stage==8 and not colors.busy() then
      healthy();checkMaps('brian','clothing',true);checkMaps('brian','skin',false)
      report.reload=true;report.builds=builds
      report.files=FS:findFiles('/temp/hotw/appearance/','*',0,false,false)
      assert(#report.files<=2,'Temporary color files accumulated')
      be:getPlayerVehicle(0):reset();nextStage(9)
    elseif stage==9 and elapsed-at>3 then
      healthy();checkMaps('brian','clothing',true)
      guihooks.trigger('HotwCharacterColorsUIStart');nextStage(10)
    elseif stage==10 and report.ui then
      assert(report.ui.success,report.ui.error)
      healthy()
      report.files=FS:findFiles('/temp/hotw/appearance/','*',0,false,false)
      assert(#report.files<=2,'Apply accumulated temporary color files')
      report.success=true;report.finished=true
    end
    if elapsed>300 then error('Character color validation timed out at stage '..stage) end
  end)
  if not ok then report.error=tostring(err);report.stage=stage;report.finished=true end
  if report.finished then jsonWriteFile('/settings/hotw_hand_anchor_result.json',report,true) end
end
return M
