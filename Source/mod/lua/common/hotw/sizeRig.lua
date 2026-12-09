-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Native node setters and the shape importer use rigid joint transforms.
-- Resize vertices and bind positions together, never scale an inverse bind:
-- the importer decomposes that matrix and can discard its scale.
local M={}
local m=require('hotw/clipIK').rigMath
function M.prepare(spec,sizes)
  spec.sizes=sizes or {body=1,hands=1,feet=1}
  local s=spec.sizes;spec.handFactor=s.hands
  spec.wheelGrips=require('hotw/clipIK').neutralGripOffsets()
  for side,p in pairs(spec.wheelGrips)do spec.wheelGrips[side]=m.scale(p,spec.scale)end
  spec.unscaled=spec.unscaled or{rest=spec.rest,bind=spec.bind,feet=spec.feet}
  local originalRest,originalBind=spec.unscaled.rest,spec.unscaled.bind
  local pivot=m.pos(originalRest[1])
  spec.rest={};spec.bind={};spec.handBones={};spec.sizeFactors={}
  for i,b in ipairs(spec.nodes)do
    local side=spec.sides[i]
    local hand=side and spec.names['motion.hand.'..side]
    local isHand=hand and i>=hand
    spec.handBones[i]=isHand and side or nil
    local toeSide=spec.originalSkin and b.name:match('^motion%.calf_endpoint%.([LR])$')
    local isFoot=toeSide or b.name:match('^motion%.foot%.[LR]$')
    spec.sizeFactors[b.id]=isHand and s.hands or isFoot and s.feet or s.body
    for _,pair in ipairs({{originalRest,spec.rest},{originalBind,spec.bind}})do
      local input,output=pair[1],pair[2];local p=m.pos(input[i])
      if isHand then
        local wrist=m.pos(input[hand])
        p=m.add(m.add(pivot,m.scale(m.sub(wrist,pivot),s.body)),m.scale(m.sub(p,wrist),s.hands))
      elseif toeSide then
        local ankle=m.pos(input[spec.names['motion.foot.'..toeSide]])
        p=m.add(m.add(pivot,m.scale(m.sub(ankle,pivot),s.body)),m.scale(m.sub(p,ankle),s.feet))
      else p=m.add(pivot,m.scale(m.sub(p,pivot),s.body))end
      output[i]=m.matrix(m.rot(input[i]),p)
    end
  end
  local contacts={}
  for side,c in pairs(spec.unscaled.feet)do
    contacts[side]={};for k,v in pairs(c)do contacts[side][k]=v end
    contacts[side].position=m.scale(c.position,s.feet)
    if c.heel then contacts[side].heel=m.scale(c.heel,s.feet)end
  end
  spec.feet=contacts
  spec.sizeFactors.sizes=s;spec.sizeFactors.nodes=spec.nodes
  spec.sizeFactors.before=originalBind;spec.sizeFactors.after=spec.bind
end
-- One active character template: parsing weights/coordinates and splitting XML
-- happens on character load, not for every Apply. No model collection is kept.
local prepared
local function numbers(raw)
  local out={};for n in raw:gmatch('%S+')do out[#out+1]=assert(tonumber(n))end;return out
end
local function encoded(values)
  local out={};for i,n in ipairs(values)do out[i]=string.format('%.9g',n)end;return table.concat(out,' ')
end
local function template(source)
  if prepared and prepared.source==source then return prepared end
  local slots,meshes={},{}
  local function slot(data)
    slots[#slots+1]=data;return '@@HOTW_SIZE_'..#slots..'@@'
  end
  local text=source:gsub('(<skin.-</skin>)',function(skin)
    local names=skin:match('<Name_array[^>]*>(.-)</Name_array>');if not names then return skin end
    local order={};for name in names:gmatch('%S+')do order[#order+1]=name end
    meshes[assert(skin:match('<skin source="#([^"]+)"'))]={order=order,
      weights=numbers(assert(skin:match('<float_array[^>]*id="[^"]+_weights_array"[^>]*>(.-)</float_array>'))),
      counts=numbers(assert(skin:match('<vcount>(.-)</vcount>'))),
      indices=numbers(assert(skin:match('<v>(.-)</v>')))}
    return(skin:gsub('(<float_array[^>]*id="[^"]+_binds_array"[^>]*>)(.-)</float_array>',function(prefix,raw)
      return prefix..slot({kind='bind',order=order,values=numbers(raw)})..'</float_array>'
    end))
  end)
  text=text:gsub('(<geometry.-</geometry>)',function(geometry)
    local mesh=meshes[geometry:match('<geometry id="([^"]+)"')];if not mesh then return geometry end
    return(geometry:gsub('(<float_array[^>]*id="[^"]+_pos_array"[^>]*>)(.-)</float_array>',function(prefix,raw)
      return prefix..slot({kind='vertices',mesh=mesh,values=numbers(raw)})..'</float_array>'
    end))
  end)
  text=text:gsub('(<node[^>]*id="([^"]+)"[^>]*>%s*<matrix[^>]*>)(.-)</matrix>',function(prefix,id,raw)
    return prefix..slot({kind='node',id=id,raw=raw})..'</matrix>'
  end)
  -- Keep immutable XML fragments. Rendering never scans/copies the complete
  -- geometry once per bone and does not parse a single numeric string.
  local parts,cursor={},1
  for start,id,finish in text:gmatch('()@@HOTW_SIZE_(%d+)@@()')do
    parts[#parts+1]=text:sub(cursor,start-1);parts[#parts+1]=slots[tonumber(id)];cursor=finish
  end
  parts[#parts+1]=text:sub(cursor)
  prepared={source=source,parts=parts};return prepared
end
function M.shape(source,factors)
  local model=template(source)
  if not factors or not factors.sizes or(factors.sizes.body==1 and factors.sizes.hands==1 and factors.sizes.feet==1)then return source end
  local before,after,locals={},{},{}
  for i,b in ipairs(factors.nodes)do
    before[b.id]=m.pos(factors.before[i]);after[b.id]=m.pos(factors.after[i])
    local a=b.parent>0 and m.relative(factors.after[b.parent],factors.after[i])or factors.after[i]
    locals[b.id]=encoded(a)
  end
  local result={}
  for index,part in ipairs(model.parts)do
    if type(part)=='string'then result[index]=part
    elseif part.kind=='node'then result[index]=locals[part.id]or part.raw
    elseif part.kind=='bind'then
      local values={};for n,v in ipairs(part.values)do values[n]=v end
      for j,name in ipairs(part.order)do
        local scale=factors[name]
        local delta=m.sub(m.scale(before[name],scale),after[name])
        local offset=(j-1)*16
        -- Some character skins keep authored offsets between their inverse
        -- binds and the shared joints. Scale those offsets with the vertices.
        for row=0,2 do
          local n=offset+row*4
          values[n+4]=scale*values[n+4]+values[n+1]*delta[1]+values[n+2]*delta[2]+values[n+3]*delta[3]
        end
      end
      result[index]=encoded(values)
    else
      local mesh=part.mesh;local offsets,scales={},{}
      for j,name in ipairs(mesh.order)do
        local a,b,s=before[name],after[name],factors[name]
        offsets[j]={b[1]-s*a[1],b[2]-s*a[2],b[3]-s*a[3]};scales[j]=s
      end
      local values={};local pair=1
      for v,count in ipairs(mesh.counts)do
        local offset=(v-1)*3;local x,y,z=part.values[offset+1],part.values[offset+2],part.values[offset+3]
        local px,py,pz,total=0,0,0,0
        for _=1,count do
          local joint=mesh.indices[pair]+1;local w=mesh.weights[mesh.indices[pair+1]+1];pair=pair+2
          local t,s=offsets[joint],scales[joint]
          px=px+w*(t[1]+s*x);py=py+w*(t[2]+s*y);pz=pz+w*(t[3]+s*z)
          total=total+w
        end
        -- Match the importer's normalized contribution without overwriting
        -- the authored weights. Raw sums below one pull vertices to the origin.
        if total>0 then px,py,pz=px/total,py/total,pz/total
        else px,py,pz=x,y,z end
        values[v]=string.format('%.9g %.9g %.9g',px,py,pz)
      end
      result[index]=table.concat(values,' ')
    end
  end
  return table.concat(result)
end
return M
