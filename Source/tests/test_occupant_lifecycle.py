# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Exercise HOTW lifecycle with the installed BeamNG spawn cache/mod manager."""
from pathlib import Path
import argparse
import re
import sys

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--game-root', type=Path,
                    default=Path('G:/SteamLibrary/steamapps/common/BeamNG.drive'))
args = parser.parse_args()
sys.path.insert(0, str(root / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime


def native_function(path, name):
    source = path.read_text(encoding='utf-8-sig')
    match = re.search(r'local function ' + name + r'\([^\n]*\).*?\nend', source, re.S)
    assert match, f'Review changed native function: {name}'
    return match.group(0)


lua = LuaRuntime()
loader = args.game_root / 'lua/common/jbeam/loader.lua'
lua.globals().native_loader = (
    'local cache={}\n' + native_function(loader, 'loadVehicleStage1') + '\n' +
    native_function(loader, 'onFileChanged') +
    '\nreturn {load=loadVehicleStage1,onFileChanged=onFileChanged}')
lua.globals().native_deactivate = native_function(
    args.game_root / 'lua/ge/extensions/core/modmanager.lua', 'deactivateMod')
lua.globals().extension_source = (root / 'mod/lua/ge/extensions/hotw.lua').read_text()
lua.execute(r'''
function deepcopy(t)
  if type(t)~='table' then return t end
  local out={} for k,v in pairs(t) do out[k]=deepcopy(v) end return out
end
function log() end
table.clear=function(t)for k in pairs(t)do t[k]=nil end end
local empty='hotw_native_occupant_empty'
local function run(mode)
  local enabled,mounted,loaded=true,true,true
  local replay='inactive'
  local hotw,loader
  local invalidations,phases,reloads,unloads,registrations,scans=0,0,0,0,0,0
  local vehicles={}
  local split,assignments,assignmentEditing=false,{[0]=1,[1]=2},false
  local cameras={[0]={cam='driver'},[1]={cam='orbit'}}
  local visualReplies,visualSyncs={},{}
  local function stock(id)
    local data={props=id==3 and {} or {[0]={mesh='character_head',partPath='/seat/occupant_generic',cid=7}},
      flexbodies={[0]={mesh='character_torso',partPath='/seat/occupant_generic',cid=9}},
      occupantSlots={FL={id='FL'}},camerasInternal={FL={}},
      nodes={[0]={name='native_seat'}},
      foreign={mesh=empty,partPath='/other/mod'}}
    -- Same stock names in a different part must remain untouched.
    data.props[1]={mesh='character_head',partPath='/other/mod',cid=50}
    data.flexbodies[1]={mesh=empty,partPath='/other/mod',cid=51}
    return data
  end
  local function build(id,config)
    phases=phases+1
    local data=stock(id)
    if loaded then hotw.onJbeamLoadingPhase2(nil,id,data) end
    return {vdata=data,config=config}
  end
  local loaderEnv=setmetatable({
    profilerPushEvent=function()end,profilerPopEvent=function()end,
    hashStringSHA256=function(s)return s end,dumps=function()return ''end,
    jsonEncode=function(c)return c.key end,
    jbeamUtils={stringBufferEncode=deepcopy,stringBufferDecode=deepcopy},
    loadJbeam=function(id,progress,dirs,config)return build(id,config)end,
    loadBundle=function(id,bundle)
      -- The native mesh stage renames instances and records originalMesh.
      for _,entries in ipairs({bundle.vdata.props,bundle.vdata.flexbodies})do
        for _,entry in pairs(entries)do
          entry.originalMesh=entry.mesh;entry.mesh=entry.mesh..'_instance_'..id
        end
      end
      return vehicles[id]
    end,
    cacheVehicleBundleForEditor=function()end,editorVehicleCache={},
  },{__index=_G})
  local chunk=assert(loadstring(native_loader));setfenv(chunk,loaderEnv);loader=chunk()
  local nativeInvalidate=loader.onFileChanged
  loader.onFileChanged=function()invalidations=invalidations+1;nativeInvalidate()end
  local blank=setmetatable({}, {__index=function()return function()end end})
  local settings={get=function()return {general={enabled=enabled}}end,
    clearSession=function()end,
    state=function()return {general={enabled=enabled},success=true}end,
    apply=function(value)enabled=value.general.enabled;return {general={enabled=enabled},success=true}end}
  local wheels={register=function()registrations=registrations+1 end,
    unregister=function()end,clearSession=function()end}
  local env=setmetatable({
    require=function(name)
      if name=='hotw/uiSettings'then return settings end
      if name=='hotw/wheelSettings'then return wheels end
      if name=='hotw/leverSettings'then return {handbrake=blank} end
      if name=='hotw/splitScreenDrivers'then return {players=function()if split then return {0,1}end end,clear=function()end,module=function()return blank end} end
      if name=='jbeam/loader'then return loader end
      return blank
    end,
    jsonReadFile=function()return {}end,
    FS={fileExists=function()return mounted end},
    core_replay={getState=function()return replay end},
    gameplay_seatOccupants={onVehicleResetted=function(id)
      assert(vehicles[id].bundle.vdata.flexbodies[0].originalMesh=='character_torso','Visual sync ran before geometry restoration')
      visualSyncs[id]=(visualSyncs[id]or 0)+1
    end,refreshOccupantMeshes=function()end},
    core_vehicleBridge={requestValue=function(vehicle,callback)
      visualReplies[#visualReplies+1]=callback
    end},
    core_vehicle_manager={getVehicleData=function(id)return vehicles[id].bundle end},
    be={getObjectCount=function()scans=scans+1;return #vehicles end,
      getObject=function(_,i)return vehicles[i+1]end,
      getObjectByID=function(_,id)return vehicles[id]end,
      getPlayerVehicleID=function(_,p)return assignments[p]or -1 end,
      enterVehicle=function(_,p,vehicle)assignments[p]=vehicle:getID()end,
      getPlayerVehicle=function(_,p)return vehicles[assignments[p or 0]]end},
    core_multiseat={getPlayers=function()if split or mode=='multiseatToggle'then return {0,1}end return {0}end,
      beginConfigurationEdit=function()assignmentEditing=true end,
      endConfigurationEdit=function()assignmentEditing=false end,
      isConfigurationEditActive=function()return assignmentEditing end},
    core_camera={getContextIdForPlayer=function(p)return p end,
      getContextCameraState=function(p)return cameras[p]end,
      setContextCameraState=function(p,value)cameras[p]=value end},
  },{__index=_G})
  env.extensions={unload=function(name)
    assert(name=='hotw');unloads=unloads+1;loaded=false;hotw.onExtensionUnloaded()
  end}
  local chunk=assert(loadstring(extension_source));setfenv(chunk,env);hotw=chunk()
  for id=1,3 do
    local vehicle={getID=function()return id end,autoEnterVehicle='true'}
    function vehicle:getField(name)return self[name]end
    function vehicle:setField(name,_,value)self[name]=value end
    function vehicle:reload(external)
      assert(replay~='playback','Reload must not interrupt recorded state')
      if self.bundle and not external then
        assert(self.autoEnterVehicle=='false','Occupant reload allowed native auto-entry')
        if split or mode=='multiseatToggle' then
          assert(assignmentEditing,'Assignments were not protected during native reload')
          assignments[0],assignments[1]=assignments[1],assignments[0]
          cameras[0],cameras[1]={cam='free'},{cam='free'}
        end
      end
      reloads=reloads+1
      self.bundle=loader.load(id,'/vehicles/test/',{key=tostring(id)})
      self.bundle.activePlayer=id==1 and 0 or id==2 and 1 or nil
    end
    if mode=='startup'then loaded=false end
    vehicles[id]=vehicle;vehicle:reload()
  end
  local function check(hidden,awaitingNative)
    for id,vehicle in ipairs(vehicles)do
      local data=vehicle.bundle.vdata
      if not awaitingNative then assert(vehicle.autoEnterVehicle=='true','Vehicle auto-entry setting was not restored after reload') end
      assert(data.occupantSlots.FL and data.camerasInternal.FL and data.nodes[0].name=='native_seat')
      assert(data.foreign.mesh==empty and data.foreign.partPath=='/other/mod')
      for _,entries in ipairs({data.props,data.flexbodies})do
        for _,entry in pairs(entries)do
          if entry.partPath=='/seat/occupant_generic'then
            assert((entry.originalMesh==empty)==hidden,'Wrong native geometry on vehicle '..id)
            assert(entry.cid==7 or entry.cid==9)
          elseif entry.cid==50 then assert((entry.originalMesh or entry.mesh)=='character_head')
          elseif entry.cid==51 then assert((entry.originalMesh or entry.mesh)==empty)end
        end
      end
    end
  end
  local function pump(dt)for i=1,4 do if loaded then hotw.onUpdate(dt or .01)end end end
  if mode=='startup'then
    check(false);loaded=true;hotw.onExtensionLoaded();pump(.01);check(true)
    assert(invalidations==1)
    local before,scansBefore=reloads,scans
    for i=1,120 do pump(.01)end
    assert(reloads==before and scans==scansBefore,'Stable updates scanned/reloaded vehicles')
    return
  end
  check(true)
  if mode=='splitToggle' or mode=='multiseatToggle'then
    split=mode=='splitToggle'
    for _,enabled in ipairs({false,true,false,true})do
      hotw.setEnabled(enabled);pump(.01);check(enabled)
      assert(assignments[0]==1 and assignments[1]==2,'Occupant reload switched player vehicles')
      assert(not assignmentEditing,'Occupant reload left multiseat locked')
      assert(cameras[0].cam=='driver' and cameras[1].cam=='orbit','Occupant reload switched player cameras')
    end
  elseif mode=='toggle'then
    hotw.setEnabled(false)
    -- Reproduce the cause with BeamNG's real cache: reload skips Phase 2.
    local before=phases;vehicles[1]:reload(true)
    assert(phases==before);check(true)
    pump(.01);check(false);assert(invalidations==1)
    local before=reloads;for i=1,20 do pump(.01)end
    assert(reloads==before and invalidations==1,'Stable updates repeated lifecycle work')
    hotw.setEnabled(true);pump(.01);check(true)
    hotw.setEnabled(false);hotw.setEnabled(true)
    before=reloads;pump(.01);check(true);assert(reloads==before)
    -- A new config must also compile under the current policy.
    hotw.applyInterfaceSettings({general={enabled=false}});pump(.01);check(false)
    vehicles[3].bundle=build(3,{key='fresh'})
    assert(vehicles[3].bundle.vdata.flexbodies[0].mesh=='character_torso')
  elseif mode=='unload'then
    env.extensions.unload('hotw');check(false,true);assert(invalidations==1 and unloads==1)
    assert(#visualReplies==3,'Forced unload lost pending native visual sync')
    for _,callback in ipairs(visualReplies)do callback()end
    for id=1,3 do assert(visualSyncs[id]==1,'Native bridge did not finish after unload')end
    vehicles[1]:reload(true);check(false)
  else
    if mode=='replayToggle'or mode=='replayDisable'then replay='playback'end
    if mode=='replayToggle'then
      hotw.setEnabled(false);local before=reloads
      for i=1,5 do pump(.01)end
      assert(reloads==before and unloads==0);check(true)
      replay='inactive';pump(.01);check(false)
      hotw.setEnabled(true);pump(.01);check(true)
    else
      hotw.onModDeactivated({modID='OTHER'});pump(.01);check(true)
      hotw.onModDeactivated({modID='HANDSONTHEWHEEL'});pump(.01)
      assert(unloads==0,'Another mounted HOTW copy must retain the extension')
      local managerEnv=setmetatable({mods={hotw={fullpath='/mods/hotw.zip',modID='HANDSONTHEWHEEL'}},
        FS={isMounted=function()return mounted end,unmount=function()mounted=false end},
        _getModFsNotifFileList=function()return {}end,stateChanged=function()end,
        onFileChanged=function()end,
        extensions={hook=function(name,mod)assert(name=='onModDeactivated');hotw.onModDeactivated(mod)end},
      },{__index=_G})
      managerEnv._G=managerEnv
      local chunk=assert(loadstring(native_deactivate..'\nreturn deactivateMod'))
      setfenv(chunk,managerEnv);chunk()('hotw')
      if mode=='immediateUnload'then env.extensions.unload('hotw')else pump(.01)end
      if mode=='immediateUnload'then for _,callback in ipairs(visualReplies)do callback()end end
      if replay=='playback'then
        assert(unloads==0);check(true)
        replay='inactive';pump(.01)
      end
      assert(unloads==1,'Repository disable must finish unloading');check(false)
      -- Cache cannot retain the replacement after the extension disappears.
      vehicles[1]:reload(true);check(false)
      mounted=true;loaded=true;hotw.onModActivated({modID='HANDSONTHEWHEEL'})
      pump(.01);check(true);assert(registrations==1)
    end
  end
end
for _,mode in ipairs({'startup','toggle','splitToggle','multiseatToggle','disable','replayToggle','replayDisable','unload','immediateUnload'})do run(mode)end
''')
print('PASS: native spawn-cache reproduction; toggle off/on; all loaded vehicles; torso-only seats; '
      'repository unmount/re-activation; replay deferral; unload restoration; seat metadata preserved.')
