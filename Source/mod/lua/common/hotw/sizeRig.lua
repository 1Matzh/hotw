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
  local pivot=m.pos(spec.rest[1]);local originalRest,originalBind=spec.rest,spec.bind
  spec.rest={};spec.bind={};spec.handBones={};spec.sizeFactors={}
  for i,b in ipairs(spec.nodes)do
    local side=spec.sides[i]
    local hand=side and spec.names['DRIVER:RIG_HAND_'..side]
    local isHand=hand and i>=hand
    spec.handBones[i]=isHand and side or nil
    spec.sizeFactors[b.id]=isHand and s.hands or b.name:match('RIG_Hill_[LR]$')and s.feet or s.body
    for _,pair in ipairs({{originalRest,spec.rest},{originalBind,spec.bind}})do
      local input,output=pair[1],pair[2];local p=m.pos(input[i])
      if isHand then
        local wrist=m.pos(input[hand])
        p=m.add(m.add(pivot,m.scale(m.sub(wrist,pivot),s.body)),m.scale(m.sub(p,wrist),s.hands))
      else p=m.add(pivot,m.scale(m.sub(p,pivot),s.body))end
      output[i]=m.matrix(m.rot(input[i]),p)
    end
  end
  local contacts={}
  for side,c in pairs(spec.feet)do
    contacts[side]={};for k,v in pairs(c)do contacts[side][k]=v end
    contacts[side].position=m.scale(c.position,s.feet)
    if c.heel then contacts[side].heel=m.scale(c.heel,s.feet)end
  end
  spec.feet=contacts
  spec.sizeFactors.sizes=s;spec.sizeFactors.nodes=spec.nodes
  spec.sizeFactors.before=originalBind;spec.sizeFactors.after=spec.bind
end
function M.shape(source,factors)
  if not factors or not factors.sizes or(factors.sizes.body==1 and factors.sizes.hands==1 and factors.sizes.feet==1)then return source end
  local before,after={},{}
  for i,b in ipairs(factors.nodes)do before[b.id]=m.pos(factors.before[i]);after[b.id]=m.pos(factors.after[i])end
  local function numbers(raw)local out={}for n in raw:gmatch('%S+')do out[#out+1]=assert(tonumber(n))end;return out end
  local function encoded(values)for i,n in ipairs(values)do values[i]=string.format('%.9g',n)end;return table.concat(values,' ')end
  local meshes={}
  source=source:gsub('(<skin.-</skin>)',function(skin)
    local names=skin:match('<Name_array[^>]*>(.-)</Name_array>');local order={}
    if not names then return skin end
    for name in names:gmatch('%S+')do order[#order+1]=name end
    local weights=numbers(assert(skin:match('<float_array[^>]*id="[^"]+_weights_array"[^>]*>(.-)</float_array>')))
    local counts=numbers(assert(skin:match('<vcount>(.-)</vcount>')))
    local indices=numbers(assert(skin:match('<v>(.-)</v>')))
    meshes[assert(skin:match('<skin source="#([^"]+)"'))]={order=order,weights=weights,counts=counts,indices=indices}
    return(skin:gsub('(<float_array[^>]*id="[^"]+_binds_array"[^>]*>)(.-)</float_array>',function(prefix,raw)
      local values=numbers(raw)
      for j,name in ipairs(order)do
        local delta=m.sub(before[name],after[name]);local offset=(j-1)*16
        for row=0,2 do local n=offset+row*4;values[n+4]=values[n+4]+values[n+1]*delta[1]+values[n+2]*delta[2]+values[n+3]*delta[3]end
      end
      return prefix..encoded(values)..'</float_array>'
    end))
  end)
  source=source:gsub('(<geometry.-</geometry>)',function(geometry)
    local mesh=meshes[geometry:match('<geometry id="([^"]+)"')];if not mesh then return geometry end
    return(geometry:gsub('(<float_array[^>]*id="[^"]+_pos_array"[^>]*>)(.-)</float_array>',function(prefix,raw)
      local values=numbers(raw);local index=1
      for v,count in ipairs(mesh.counts)do
        local offset=(v-1)*3;local x,y,z=values[offset+1],values[offset+2],values[offset+3];local p={0,0,0}
        for _=1,count do
          local name=mesh.order[mesh.indices[index]+1];local weight=mesh.weights[mesh.indices[index+1]+1];index=index+2
          local a,b,s=before[name],after[name],factors[name]
          p[1]=p[1]+weight*(b[1]+s*(x-a[1]));p[2]=p[2]+weight*(b[2]+s*(y-a[2]));p[3]=p[3]+weight*(b[3]+s*(z-a[3]))
        end
        values[offset+1],values[offset+2],values[offset+3]=p[1],p[2],p[3]
      end
      return prefix..encoded(values)..'</float_array>'
    end))
  end)
  local locals={}
  for i,b in ipairs(factors.nodes)do
    local a=b.parent>0 and m.relative(factors.after[b.parent],factors.after[i])or factors.after[i]
    local values={};for n=1,16 do values[n]=a[n]end
    locals[b.id]=encoded(values)
  end
  source=source:gsub('(<node[^>]*id="([^"]+)"[^>]*>%s*<matrix[^>]*>)(.-)</matrix>',function(prefix,id,raw)return prefix..(locals[id]or raw)..'</matrix>'end)
  return source
end
return M
