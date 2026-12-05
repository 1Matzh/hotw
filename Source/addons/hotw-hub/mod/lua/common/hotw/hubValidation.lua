-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- The game validates downloaded data independently of the browser.
local M={maxFile=80*1024*1024,maxCharacter=220*1024*1024,maxFiles=162}
local materialFields={Stages=true,alphaRef=true,alphaTest=true,castShadows=true,class=true,doubleSided=true,dynamicCubemap=true,mapTo=true,materialTag0=true,name=true,subSurface=true,subSurfaceIntensity=true,version=true}
local stageFields={ambientOcclusionMap=true,baseColorFactor=true,baseColorMap=true,diffuseColor=true,diffuseMap=true,emissiveFactor=true,emissiveIntensityNits=true,emissiveMap=true,metallicFactor=true,metallicMap=true,normalMap=true,normalMapStrength=true,opacityFactor=true,opacityMap=true,roughnessFactor=true,roughnessMap=true,specular=true,specularPower=true}
local function texture(path)
 return type(path)=='string'and not path:find('..',1,true)and
  (path:match('^textures/[a-zA-Z0-9_.%-]+%.png$')or path:match('^textures/[a-zA-Z0-9_.%-]+%.dds$')or
   path:match('^pbr/[a-zA-Z0-9_.%-]+%.png$')or path:match('^pbr/[a-zA-Z0-9_.%-]+%.dds$'))
end
function M.materials(materials,id)
 assert(type(materials)=='table'and next(materials),'Invalid character materials.')
 local prefix='/hotw/characters/'..id..'/'
 local namespace='^hotw_character_'..id:gsub('%-','_')..'_[a-zA-Z0-9_]+$'
 local count=0
 for key,mat in pairs(materials)do
  count=count+1
  assert(count<=128 and type(key)=='string'and key:match(namespace)and type(mat)=='table'and mat.class=='Material'and mat.name==key and mat.mapTo==key,'Invalid character material class or namespace.')
  for field in pairs(mat)do assert(materialFields[field],'Unsupported character material field.')end
  if mat.subSurface~=nil or mat.subSurfaceIntensity~=nil then
   -- BeamNG's JSON decoder rounds the decimal spelling of 3/255 differently from Lua arithmetic.
   local intensity=mat.subSurfaceIntensity
   assert(mat.version==1.5 and mat.subSurface==true and type(intensity)=='number'and
    math.abs(intensity-3/255)<1e-12,'Invalid character motion blur material tag.')
  end
  assert(type(mat.Stages)=='table'and#mat.Stages>0 and#mat.Stages<=4,'Invalid material stages.')
  for _,stage in ipairs(mat.Stages)do
   assert(type(stage)=='table','Invalid material stage.')
   for field,value in pairs(stage)do
    assert(stageFields[field],'Unsupported material stage field.')
    if field:sub(-3)=='Map'then assert(type(value)=='string'and value:sub(1,#prefix)==prefix and texture(value:sub(#prefix+1)),'External material texture rejected.')end
   end
  end
 end
end
function M.model(model,id)
 assert(type(model)=='string'and#model>0 and#model<=M.maxFile,'Invalid character model size.')
 assert(not model:upper():find('<!DOCTYPE',1,true)and not model:upper():find('<!ENTITY',1,true),'External XML declaration rejected.')
 local prefix='/hotw/characters/'..id..'/'
 local stack,roots,nodes={},0,0
 local parser=require('libs/slaxml/slaxml'):parser{
  startElement=function(name,namespace)
   nodes=nodes+1;assert(nodes<=1000000 and#stack<128,'Character model is too complex.')
   if#stack==0 then
    roots=roots+1;assert(roots==1 and name=='COLLADA'and type(namespace)=='string'and namespace:match('/COLLADASchema$'),'Invalid Collada root.')
   end
   stack[#stack+1]=name
  end,
  attribute=function(name,value)
   if name=='url'or name=='source'or(name=='target'and(stack[#stack]or''):match('^instance_'))then
    assert(value:sub(1,1)=='#','External model reference rejected.')
   end
  end,
  text=function(value)
   if stack[#stack]=='init_from'then
    value=value:match('^%s*(.-)%s*$')
    assert(texture(value)or(value:sub(1,#prefix)==prefix and texture(value:sub(#prefix+1)))or value:match('^[a-zA-Z_][a-zA-Z0-9_%-]*$'),'External model texture rejected.')
   elseif#stack==0 then assert(not value:find('%S'),'Text outside the model root.')end
  end,
  closeElement=function(name)assert(stack[#stack]==name,'Unbalanced character model.');stack[#stack]=nil end,
  pi=function(name)assert(name=='xml'and roots==0,'Unsupported XML instruction.')end
 }
 parser:parse(model,{stripWhitespace=true})
 assert(roots==1 and#stack==0,'Incomplete character model.')
end
function M.metadata(name,data,id)
 assert(type(data)=='table','Invalid character metadata.')
 if name=='colors.json'then
  assert(#data<=128,'Too many character color entries.')
  local prefix='/hotw/characters/'..id..'/'
  local namespace='^hotw_character_'..id:gsub('%-','_')..'_[a-zA-Z0-9_]+$'
  for _,color in pairs(data)do
   assert(type(color)=='table'and type(color.material)=='string'and color.material:match(namespace)and
    (color.field=='baseColorMap'or color.field=='diffuseMap')and(color.group=='skin'or color.group=='clothing'),'Invalid character color binding.')
   for _,key in ipairs({'map','source'})do
    local value=color[key];assert(type(value)=='string'and value:sub(1,#prefix)==prefix and texture(value:sub(#prefix+1)),'External color texture rejected.')
   end
  end
 elseif name=='fullbody.json'then
  local humanoid=data.skeletonProfile=='hotw-humanoid-v4' and data.boneCount==74
  local retainedSkin=data.skeletonProfile=='hotw-motion-original-skin' and data.boneCount==57 and data.originalSkin==true
  assert(type(data.meshes)=='table' and (humanoid or retainedSkin),'Unsupported HOTW skeleton profile.')
 elseif name=='feet.json'then assert(type(data.contacts)=='table','Missing character foot metadata.')end
end
M.texture=texture
return M
