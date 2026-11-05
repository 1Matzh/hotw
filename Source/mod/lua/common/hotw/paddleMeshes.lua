-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Split indexed paddle assemblies from the player's installed vehicle meshes.
local M={}
local catalog,cache
local folder='/temp/hotw/paddle-meshes/'
local function escape(s)return(s:gsub('(%W)','%%%1'))end
local function xml(s)return(s:gsub('&','&amp;'):gsub('"','&quot;'):gsub('<','&lt;'))end
local function build(name,definition)
  cache=cache or{}
  if cache[name]then return cache[name]end
  local source=readFile(definition.path)
  if not source then return end
  local geometry=source:match('<geometry%s+[^>]*id="'..escape(definition.geometry)..'"[^>]*>.-</geometry>')
  source=nil
  if not geometry then return end
  local count=tonumber(geometry:match('<float_array[^>]*count="(%d+)"'))
  if count~=definition.positionCount then return end
  local primitives={}
  for attrs,body in geometry:gmatch('<triangles([^>]*)>(.-)</triangles>')do
    local raw=body:match('<p[^>]*>(.-)</p>');if not raw then return end
    local values={};for value in raw:gmatch('%S+')do values[#values+1]=value end
    local spec=definition.primitives[#primitives+1]
    if not spec or tonumber(attrs:match('count="(%d+)"'))~=spec.count or #values~=spec.count*3*spec.stride then return end
    primitives[#primitives+1]={attrs=attrs,body=body,values=values,stride=spec.stride}
  end
  if #primitives~=#definition.primitives then return end
  local prefix='hotw_paddle_'..name
  local document={'<?xml version="1.0" encoding="utf-8"?>',
    '<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1"><asset><unit meter="1"/><up_axis>Z_UP</up_axis></asset>',
    '<library_effects><effect id="hotw_paddle_binding"><profile_COMMON><technique sid="common"><lambert><diffuse><color>1 1 1 1</color></diffuse></lambert></technique></profile_COMMON></effect></library_effects><library_materials>'}
  -- COLLADA requires effect bindings even when BeamNG already owns the materials.
  for _,material in ipairs(definition.materials)do document[#document+1]='<material id="'..xml(material.id)..'" name="'..xml(material.name)..'"><instance_effect url="#hotw_paddle_binding"/></material>'end
  document[#document+1]='</library_materials><library_geometries>'
  local names={}
  for _,side in ipairs({'wheel','R','L'})do
    if side~='wheel'or definition.wheel then
      local mesh=prefix..'_'..side;local part=0
      local split=geometry:gsub('<triangles([^>]*)>(.-)</triangles>',function()
        part=part+1;local primitive=primitives[part];local keep=definition.selections[side][part]
        if #keep==0 then return ''end
        local selected={}
        for _,face in ipairs(keep)do
          local first=(face-1)*3*primitive.stride
          for j=1,3*primitive.stride do selected[#selected+1]=primitive.values[first+j]end
        end
        local attrs=primitive.attrs:gsub('count="%d+"','count="'..#keep..'"')
        return '<triangles'..attrs..'>'..primitive.body:gsub('<p[^>]*>.-</p>','<p>'..table.concat(selected,' ')..'</p>')..'</triangles>'
      end)
      split=split:gsub('id="([^"]+)"',function(id)return'id="'..mesh..'_'..id..'"'end)
      split=split:gsub('source="#([^"]+)"',function(id)return'source="#'..mesh..'_'..id..'"'end)
      split=split:gsub('(<geometry[^>]-)name="[^"]*"','%1name="'..mesh..'"',1)
      document[#document+1]=split;names[side]=mesh
    end
  end
  document[#document+1]='</library_geometries><library_visual_scenes><visual_scene id="hotw_scene">'
  local transform={};for i,v in ipairs(definition.transform)do transform[i]=string.format('%.10g',v)end
  for _,side in ipairs({'wheel','R','L'})do
    local mesh=names[side]
    if mesh then
      local instance=definition.instance:gsub('url="#[^"]+"','url="#'..mesh..'_'..definition.geometry..'"')
      instance=instance:gsub('(<instance_geometry[^>]-)name="[^"]*"','%1name="'..mesh..'"',1)
      document[#document+1]='<node id="'..mesh..'" name="'..mesh..'"><matrix>'..table.concat(transform,' ')..'</matrix>'..instance..'</node>'
    end
  end
  document[#document+1]='</visual_scene></library_visual_scenes><scene><instance_visual_scene url="#hotw_scene"/></scene></COLLADA>'
  FS:directoryCreate(folder,true)
  local ok=writeFile(folder..prefix..'.dae',table.concat(document))
  if ok==false then return end
  cache[name]=names;return names
end
function M.prepare(data)
  if not data.props then return false end
  catalog=catalog or(jsonReadFile('/hotw/paddleCatalog.json')or{}).meshes or{}
  local original={};local nextId=0
  for id,p in pairs(data.props)do
    original[#original+1]=p
    if type(id)=='number'then nextId=math.max(nextId,id+1)end
  end
  local changed=false
  for _,p in ipairs(original)do
    local name=p.originalMesh or p.mesh;local spec=catalog[name]
    if spec and p.func=='steering'and not p.hotwPaddleSource and not p.hidden and not p.disabled then
      local ok,meshes=pcall(build,name,spec)
      if ok and meshes then
        local base=deepcopy(p)
        p.hotwPaddleSource=name;p.mesh=meshes.wheel or meshes.R;p.originalMesh=nil
        if not meshes.wheel then p.hotwPaddleSide='R'end
        for _,side in ipairs(meshes.wheel and{'R','L'}or{'L'})do
          local clone=deepcopy(base);clone.mesh=meshes[side];clone.originalMesh=nil;clone.pid=nil;clone.slotID=nil
          clone.cid=nextId;nextId=nextId+1;clone.hotwPaddleSource=name;clone.hotwPaddleSide=side
          data.props[clone.cid]=clone
        end
        changed=true
      elseif log then log('W','hotw','Paddle geometry unavailable for '..tostring(name)..'; retaining vehicle mesh.')end
    end
  end
  return changed
end
function M.clear()
  catalog=catalog or(jsonReadFile('/hotw/paddleCatalog.json')or{}).meshes or{}
  local owned={}
  for name in pairs(catalog)do
    if name:match('^[%w_%-]+$')then
      for _,suffix in ipairs({'.dae','.cdae','.dae.asset.json','.cdae.asset.json'})do owned['hotw_paddle_'..name..suffix]=true end
    end
  end
  local removed=0
  -- Loaded vehicle meshes need these sources until the mission ends. Match
  -- exact catalog basenames in our two flat folders; never recurse or delete
  -- generic importer material files, unknown assets or neighboring folders.
  for _,directory in ipairs({folder,'/temp'..folder})do
    for _,path in ipairs(FS:findFiles(directory,'*',0,false,false)or{})do
      local normalized=path:gsub('\\','/')
      if normalized:sub(1,#directory)==directory and owned[normalized:sub(#directory+1)]then
        FS:removeFile(path);removed=removed+1
      end
    end
    if type(FS.directoryRemove)=='function'and FS:directoryExists(directory)and #(FS:findFiles(directory,'*',-1,false,true)or{})==0 then FS:directoryRemove(directory)end
  end
  cache=nil
  return removed
end
function M.directory()return folder end
return M
