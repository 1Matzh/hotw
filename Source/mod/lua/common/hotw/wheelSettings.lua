local M={}
local path='/settings/hotw/wheels.json'
local saved,defaults,applied,activeKey,activeAsset
local generation=0
local report
function M.keyFor(p) return tostring(p.partOrigin or 'mesh')..'::'..tostring(p.originalMesh or p.mesh) end
local function zero() return {L={position={0,0,0},rotation={0,0,0}},R={position={0,0,0},rotation={0,0,0}}} end
local function load()
  if saved then return end
  local file=jsonReadFile(path)
  saved=(type(file)=='table' and file.schema==1 and type(file.wheels)=='table') and file.wheels or {}
  defaults=jsonReadFile('/hotw/wheelDefaults.json') or {}
end
function M.resolve()
  local v=be:getPlayerVehicle(0); if not v then return nil,'Entre em um veículo.' end
  local bundle=core_vehicle_manager.getVehicleData(v:getID())
  local data=bundle and bundle.vdata
  local found
  for _,p in pairs(data and data.props or {}) do
    if p.func=='steering' and p.pid~=nil and not p.disabled then
      if found then return nil,'Mais de um prop de direção: seleção automática ambígua.' end
      found=p
    end
  end
  if not found then return nil,'Este veículo não expõe um volante como prop de direção.' end
  local mesh=found.originalMesh or found.mesh
  if type(mesh)~='string' then return nil,'Volante sem identificação de malha.' end
  return {key=M.keyFor(found),mesh=mesh,part=found.partOrigin,vehicleId=v:getID()},found,data,v
end
local function validate(value)
  assert(type(value)=='table','Configuração inválida')
  local clean=zero()
  for _,side in ipairs({'L','R'}) do
    assert(type(value[side])=='table','Mão ausente')
    for _,field in ipairs({'position','rotation'}) do
      assert(type(value[side][field])=='table','Vetor ausente')
      for axis=1,3 do
        local n=tonumber(value[side][field][axis]); local limit=field=='position' and .25 or 90
        assert(n and n==n and math.abs(n)<=limit,'Ajuste fora do limite')
        clean[side][field][axis]=n
      end
    end
  end
  return clean
end
local function choose(key) return saved[key] or defaults[key] or zero() end
local function same(a,b)
  for _,s in ipairs({'L','R'}) do for _,f in ipairs({'position','rotation'}) do for i=1,3 do
    if not a[s] or not a[s][f] or a[s][f][i]~=b[s][f][i] then return false end
  end end end
  return true
end
local function isZero(c)
  for _,s in ipairs({'L','R'}) do for _,f in ipairs({'position','rotation'}) do for _,n in ipairs(c[s][f]) do if n~=0 then return false end end end end
  return true
end
local function prepare(c)
  if isZero(c) then return '/hotw/rigged/driver.dae' end
  local xml,r=require('hotw/clipIK').build(c)
  generation=generation+1
  local asset='/settings/hotw/rig-cache/driver-'..tostring(os.time())..'-'..generation..'.dae'
  FS:directoryCreate('/settings/hotw/rig-cache',true)
  assert(writeFile(asset,xml)~=false,'Não foi possível gravar o clip corrigido')
  assert(readFile(asset)==xml,'Falha ao verificar o clip corrigido')
  return asset,r
end
function M.activate(key)
  load()
  if activeKey==key then return activeAsset end
  local c=validate(choose(key)); local asset,r=prepare(c)
  applied=c; activeKey=key; activeAsset=asset; report=r
  return asset
end
function M.state()
  load(); local c,reason=M.resolve()
  if not c then return {available=false,message=reason} end
  local value=activeKey==c.key and applied or choose(c.key)
  local dirty=activeKey==c.key and not same(value,choose(c.key))
  return {available=true,key=c.key,mesh=c.mesh,part=c.part,values=value,
    origin=dirty and 'Ajuste aplicado — ainda não salvo' or saved[c.key] and 'Perfil do jogador' or defaults[c.key] and 'Perfil padrão' or 'Sem perfil — pose original',
    maxReachError=activeKey==c.key and report and report.maxReachError or 0}
end
function M.apply(key,value,save)
  local ok,result=pcall(function()
    load(); local c=assert(M.resolve(),'Nenhum volante disponível')
    assert(c.key==key,'O volante mudou. Atualize o painel antes de aplicar.')
    local clean=validate(value); local asset,r=prepare(clean)
    require('hotw/animatedActor').setAsset(asset)
    applied=clean; activeKey=key; activeAsset=asset; report=r
    if save then
      local nextSaved=deepcopy(saved); nextSaved[key]=clean
      FS:directoryCreate('/settings/hotw',true)
      jsonWriteFile(path,{schema=1,wheels=nextSaved},true)
      local verify=assert(jsonReadFile(path),'Falha ao salvar os ajustes')
      assert(verify.schema==1 and verify.wheels and verify.wheels[key],'Perfil não foi gravado')
      for _,side in ipairs({'L','R'}) do
        for _,field in ipairs({'position','rotation'}) do
          for axis=1,3 do assert(verify.wheels[key][side][field][axis]==clean[side][field][axis],'Perfil salvo não confere') end
        end
      end
      saved=nextSaved
    end
    return M.state()
  end)
  if not ok then return {success=false,message=tostring(result)} end
  result.success=true; result.message=save and 'Perfil salvo para este volante.' or 'Correção aplicada. Use Salvar para manter após reiniciar.'
  return result
end
function M.restore(key)
  load(); return M.apply(key,defaults[key] or zero(),false)
end
function M.register()
  extensions.load('ui_pause_actions')
  return extensions.ui_pause_actions.registerModButton({id='hotw.calibration',tabId='mods',label='HandsOnTheWheels',icon='steeringWheel',componentName='/ui/ui-vue/mods/hotw/Calibration.vue'})
end
function M.unregister()
  if extensions.ui_pause_actions then extensions.ui_pause_actions.unregisterModButton('hotw.calibration') end
end
M.validate=validate
return M
