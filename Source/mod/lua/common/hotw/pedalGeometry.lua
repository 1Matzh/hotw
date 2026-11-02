-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Discover unknown pedal surfaces once; never parse geometry in the render loop.
local M={}
local m=require('hotw/clipIK').rigMath
local cache,jobs,revision={},{},0
local searching=false
local function searchNotice(active)
  if searching==active then return end
  searching=active
  if not guihooks then return end
  if active then
    guihooks.trigger('toastrMsg',{label='hotw-pedal-loading',type='info',title='Hands on the Wheel: Status',
      msg='Finding pedals for this vehicle. Loading may temporarily reduce FPS.',
      config={timeOut=0,closeButton=true}})
  else guihooks.trigger('toastrClose','hotw-pedal-loading') end
end
local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local serial=0
local function binaryRead(path)
  local file=io.open(path,'rb');if not file then return end
  local raw=file:read('*all');file:close();return raw
end
local function binaryWrite(path,raw)
  local file=assert(io.open(path,'wb'),'Could not write private shape')
  local ok=file:write(raw);file:close();assert(ok,'Could not write private shape')
end
local function quoted(value) return '"'..value:gsub('\\','\\\\'):gsub('"','\\"'):gsub('[\r\n%z]','')..'"' end
local function nativeCopy(path,wanted,sourceRaw)
  -- Let the engine decode compressed/renamed shapes. Copy only the requested
  -- rigid meshes into a private, small cache shape; never change the vehicle.
  local root='/temp/hotw/pedals/';FS:directoryCreate(root,true)
  local cleanup=require('hotw/rigCache').cleanPedals
  cleanup()
  serial=serial+1;local stem=root..'probe-'..os.time()..'-'..serial
  local source='hotwPedalSource'..serial;local target='hotwPedalProbe'..serial
  local ok,result=pcall(function()
    local sourcePath=stem..'_source.cdae'
    binaryWrite(sourcePath,sourceRaw)
    local seed=[[<?xml version="1.0"?><COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1"><asset><unit meter="1"/><up_axis>Z_UP</up_axis></asset><library_geometries><geometry id="seed"><mesh><source id="positions"><float_array id="positions_array" count="9">0 0 0 .001 0 0 0 .001 0</float_array><technique_common><accessor source="#positions_array" count="3" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source><vertices id="vertices"><input semantic="POSITION" source="#positions"/></vertices><triangles count="1"><input semantic="VERTEX" source="#vertices" offset="0"/><p>0 1 2</p></triangles></mesh></geometry></library_geometries><library_visual_scenes><visual_scene id="Scene"><node id="seednode" name="seednode"><instance_geometry url="#seed"/></node></visual_scene></library_visual_scenes><scene><instance_visual_scene url="#Scene"/></scene></COLLADA>]]
    assert(writeFile(stem..'.dae',seed)~=false)
    local shape=require('hotw/rigCache').nativeShape(stem..'.dae')
    assert(writeFile(stem..'_source.cs','singleton TSShapeConstructor('..source..') {baseShape='..quoted(sourcePath)..';};')~=false)
    assert(writeFile(stem..'_native.cs','singleton TSShapeConstructor('..target..') {baseShape='..quoted(shape)..';};')~=false)
    TorqueScriptLua.exec(stem..'_source.cs');TorqueScriptLua.exec(stem..'_native.cs')
    local script={}
    for _,item in ipairs({{source,sourcePath},{target,shape}}) do
      script[#script+1]='datablock StaticShapeData('..item[1]..'Data) {shapeFile='..quoted(item[2])..';collisionType="None";}; new StaticShape('..item[1]..'Loader) {dataBlock='..item[1]..'Data;position="0 0 -10000";};'
    end
    script[#script+1]=target..'.removeObject("seednode");'
    local count=0
    for name in pairs(wanted) do
      count=count+1;local node='pad'..count;local q=quoted(name)
      script[#script+1]='if ('..source..'.getObjectIndex('..q..') >= 0) {'..target..'.addNode('..quoted(node)..',"",'..source..'.getNodeTransform('..source..'.getObjectNode('..q..'),true),true);'..target..'.addMesh('..quoted(name..'0')..','..quoted(sourcePath)..','..source..'.getMeshName('..q..',0));'..target..'.setObjectNode('..q..','..quoted(node)..');}'
    end
    script[#script+1]=target..'.saveShape('..quoted(stem..'.cdae')..');'
    -- A script sharing the DAE stem is auto-loaded by the importer. Keep the
    -- extraction script separate so loading the seed cannot execute it again.
    assert(writeFile(stem..'_copy.cs',table.concat(script,'\n'))~=false)
    TorqueScriptLua.exec(stem..'_copy.cs')
    local raw=binaryRead(stem..'.cdae')
    assert(type(raw)=='string','Could not extract native pedal meshes')
    return raw
  end)
  -- Also release partial native objects/files if import or extraction fails.
  -- CDAE output can be mirrored by the engine into /temp/temp/hotw/.
  for _,name in ipairs({source,target}) do for _,suffix in ipairs({'Loader','Data',''}) do
    local object=scenetree.findObject(name..suffix);if object then pcall(function() object:delete() end) end
  end end
  cleanup()
  if not ok then error(result) end
  return result
end
local function dot(a,b) return a[1]*b[1]+a[2]*b[2]+a[3]*b[3] end
local function cross(a,b) return {a[2]*b[3]-a[3]*b[2],a[3]*b[1]-a[1]*b[3],a[1]*b[2]-a[2]*b[1]} end
local function unit(v) return m.scale(v,1/math.max(1e-12,m.length(v))) end
local function child(n,name) for _,v in ipairs(n.el or {}) do if v.name==name then return v end end end
local function text(n) local out={};for _,v in ipairs(n and n.kids or {}) do if v.type=='text' then out[#out+1]=v.value end end;return table.concat(out) end
local function numbers(s) local a={};for n in s:gmatch('%S+') do a[#a+1]=assert(tonumber(n),'Invalid mesh number') end;return a end
local function rotate(axis,angle)
  local x,y,z=unpack(unit(axis));local c,s=math.cos(angle),math.sin(angle);local d=1-c
  return {c+x*x*d,x*y*d-z*s,x*z*d+y*s,y*x*d+z*s,c+y*y*d,y*z*d-x*s,z*x*d-y*s,z*y*d+x*s,c+z*z*d}
end
local function transform(n)
  local a=identity
  for _,v in ipairs(n.el or {}) do
    local b
    if v.name=='matrix' then b=numbers(text(v))
    elseif v.name=='translate' then b=m.matrix({1,0,0,0,1,0,0,0,1},numbers(text(v)))
    elseif v.name=='scale' then local s=numbers(text(v));b=m.matrix({s[1],0,0,0,s[2],0,0,0,s[3]},{0,0,0})
    elseif v.name=='rotate' then local s=numbers(text(v));b=m.matrix(rotate(s,math.rad(s[4])),{0,0,0}) end
    if b then assert(#b==16,'Invalid mesh transform');a=m.compose(a,b) end
  end
  return a
end
local function measure(triangles,rotation,twoSided)
  local groups={};local driver=unit({0,1,.65})
  for _,tri in ipairs(triangles) do
    local normal=cross(m.sub(tri[2],tri[1]),m.sub(tri[3],tri[1]));local area=m.length(normal)*.5
    if area>1e-10 then
      normal=unit(normal);local facing=dot(m.apply(rotation,normal),driver)
      -- Some custom pads have reversed winding or are double-sided planes.
      -- Use their real face, with its normal pointing back toward the driver.
      if twoSided and facing<0 then normal=m.scale(normal,-1);facing=-facing end
      if facing>(twoSided and .05 or .35) then
        local center=m.scale(m.add(m.add(tri[1],tri[2]),tri[3]),1/3);local group
        for _,g in ipairs(groups) do if dot(g.normal,normal)>.96 and math.abs(dot(m.sub(center,g.point),normal))<.008 then group=g;break end end
        if not group then group={normal=normal,point=center,area=0,score=0,center={0,0,0},norm={0,0,0},vertices={}};groups[#groups+1]=group end
        group.area=group.area+area;group.score=group.score+area*facing*facing
        group.center=m.add(group.center,m.scale(center,area));group.norm=m.add(group.norm,m.scale(normal,area))
        for _,p in ipairs(tri) do group.vertices[#group.vertices+1]=p end
      end
    end
  end
  local inverse=m.inverse(rotation);local lateral=m.apply(inverse,{1,0,0});local best
  for _,g in ipairs(groups) do
    local low,high=math.huge,-math.huge
    for _,p in ipairs(g.vertices) do local x=dot(p,lateral);low=math.min(low,x);high=math.max(high,x) end
    g.score=g.score*math.min((high-low)/.04,1)^2
    if not best or g.score>best.score then best=g end
  end
  if not best then return not twoSided and measure(triangles,rotation,true) or nil end
  local normal=unit(best.norm);local up=m.apply(inverse,{0,0,1});local forward=m.sub(up,m.scale(normal,dot(up,normal)))
  if m.length(forward)<.15 then up=m.apply(inverse,{0,-1,0});forward=m.sub(up,m.scale(normal,dot(up,normal))) end
  forward=unit(forward);local side=unit(cross(forward,normal))
  local x0,x1,y0,y1=math.huge,-math.huge,math.huge,-math.huge
  for _,p in ipairs(best.vertices) do
    local x,y=dot(p,side),dot(p,forward)
    x0=math.min(x0,x);x1=math.max(x1,x);y0=math.min(y0,y);y1=math.max(y1,y)
  end
  return {position=m.scale(best.center,1/best.area),normal=normal,forward=forward,area=best.area,width=x1-x0,length=y1-y0}
end
local function xml(raw,wanted,contexts)
  local result={};local first=raw:find('<library_visual_scenes',1,true)
  if not first then return result end
  local last=assert(raw:find('</library_visual_scenes>',first,true))+#'</library_visual_scenes>'-1
  local parser=require('libs/slaxml/slaxdom');local scene=parser:dom(raw:sub(first,last)).root
  local instances={};local conversion=identity
  if raw:find('>Y_UP<',1,true) then conversion={1,0,0,0,0,0,-1,0,0,1,0,0,0,0,0,1} end
  local function visit(n,parent)
    local a=n.name=='node' and m.compose(parent,transform(n)) or parent
    local name=n.attr.name
    if wanted[name] then local inst=child(n,'instance_geometry');if inst then instances[inst.attr.url:sub(2)]={name=name,transform=a} end end
    for _,v in ipairs(n.el or {}) do if v.name=='node' or v.name=='visual_scene' then visit(v,a) end end
  end
  visit(scene,conversion)
  local cursor=1
  while next(instances) do
    local a,b=raw:find('<geometry%s[^>]*>',cursor);if not a then break end
    local id=raw:sub(a,b):match('id%s*=%s*"([^"]+)"') or raw:sub(a,b):match("id%s*=%s*'([^']+)'")
    local close=assert(raw:find('</geometry>',b,true));cursor=close+#'</geometry>'
    local inst=instances[id]
    if inst then
      local geo=parser:dom(raw:sub(a,cursor-1)).root;local mesh=assert(child(geo,'mesh'));local sources={}
      for _,s in ipairs(mesh.el) do
        if s.name=='source' then local floats=child(s,'float_array');if floats then
          local technique=child(s,'technique_common');local accessor=technique and child(technique,'accessor')
          sources[s.attr.id]={values=numbers(text(floats)),stride=tonumber(accessor and accessor.attr.stride) or 1,offset=tonumber(accessor and accessor.attr.offset) or 0}
        end end
      end
      for _,s in ipairs(mesh.el) do if s.name=='vertices' then for _,v in ipairs(s.el) do if v.name=='input' and v.attr.semantic=='POSITION' then sources[s.attr.id]=sources[v.attr.source:sub(2)] end end end end
      local r=m.rot(inst.transform);local scales={m.length({r[1],r[4],r[7]}),m.length({r[2],r[5],r[8]}),m.length({r[3],r[6],r[9]})}
      for i=1,9 do r[i]=r[i]/math.max(1e-12,scales[(i-1)%3+1]) end
      local triangles={}
      for _,primitive in ipairs(mesh.el) do if primitive.name=='triangles' or primitive.name=='polylist' then
        local stride,offset,source=0,nil,nil
        for _,input in ipairs(primitive.el) do if input.name=='input' then local at=tonumber(input.attr.offset) or 0;stride=math.max(stride,at+1);if input.attr.semantic=='VERTEX' then offset=at;source=sources[input.attr.source:sub(2)] end end end
        if source and offset then
          local counts=primitive.name=='polylist' and numbers(text(child(primitive,'vcount'))) or {}
          for _,indices in ipairs(primitive.el) do if indices.name=='p' then
            local ids=numbers(text(indices));local polygon={};local ci=1;local count=primitive.name=='triangles' and 3 or counts[ci]
            for i=1,#ids,stride do
              local start=ids[i+offset]*source.stride+source.offset+1;local point={}
              for axis=1,3 do point[axis]=assert(source.values[start+axis-1])*scales[axis] end
              polygon[#polygon+1]=point
              if #polygon==count then for j=2,count-1 do triangles[#triangles+1]={polygon[1],polygon[j],polygon[j+1]} end;polygon={};ci=ci+1;count=primitive.name=='triangles' and 3 or counts[ci] end
            end
          end end
        end
      end end
      result[inst.name]=measure(triangles,contexts and contexts[inst.name] or r);instances[id]=nil
    end
  end
  return result
end
local function cached(raw,wanted,contexts)
  local mp=require('libs/lua-MessagePack/MessagePack')
  local function u32(s,at) local a,b,c,d=s:byte(at,at+3);return a+b*256+c*65536+d*16777216 end
  assert(u32(raw,1)%256==31,'Unsupported cached mesh version')
  local headerSize=u32(raw,5);local header=mp.unpack(raw:sub(9,8+headerSize))
  assert(not header.compression,'Compressed cached mesh is unavailable')
  local nextValue=mp.unpacker(raw:sub(9+headerSize));local function read() local _,v=nextValue();return v end
  for i=1,6 do read() end
  local function vector() local n,size,data=read(),read(),read();assert(type(data)=='string' and #data==n*size,'Invalid cached vector');return {n=n,size=size,data=data} end
  local vectors={};local fields={'nodes','objects','subShapeFirstNode','subShapeFirstObject','subShapeNumNodes','subShapeNumObjects','defaultRotations','defaultTranslations','nodeRotations','nodeTranslations','nodeUniformScales','nodeAlignedScales','nodeArbitraryScaleFactors','nodeArbitraryScaleRots','groundTranslations','groundRotations','objectStates','triggers','details'}
  for _,name in ipairs(fields) do vectors[name]=vector() end
  local names={};for i=1,read() do names[i]=read() end
  local function view(vector,size,signed,floating)
    return setmetatable({}, {__index=function(_,index)
      local at=index*size+1;local n=0
      for i=size-1,0,-1 do n=n*256+assert(vector.data:byte(at+i),'Truncated cached value') end
      if floating then
        local sign=n>=2147483648 and -1 or 1;local exponent=math.floor(n/8388608)%256;local mantissa=n%8388608
        assert(exponent<255,'Non-finite mesh coordinate')
        return sign*(exponent==0 and mantissa*2^-149 or (1+mantissa/8388608)*2^(exponent-127))
      end
      if signed and n>=2^(size*8-1) then n=n-2^(size*8) end
      return n
    end})
  end
  local nodes=view(vectors.nodes,4,true);local translations=view(vectors.defaultTranslations,4,false,true);local rotations=view(vectors.defaultRotations,2,true)
  local world={}
  for i=0,vectors.nodes.n-1 do
    local q={};local length=0;for j=0,3 do q[j+1]=tonumber(rotations[i*4+j])/32767;length=length+q[j+1]^2 end
    local x,y,z,w=unpack(q);length=math.sqrt(length);x,y,z,w=x/length,y/length,z/length,w/length
    local r={1-2*(y*y+z*z),2*(x*y+z*w),2*(x*z-y*w),2*(x*y-z*w),1-2*(x*x+z*z),2*(y*z+x*w),2*(x*z+y*w),2*(y*z-x*w),1-2*(x*x+y*y)}
    local t={};for j=0,2 do t[j+1]=tonumber(translations[i*3+j]) end
    local a=m.matrix(r,t);local parent=tonumber(nodes[i*5+1]);world[i]=parent>=0 and m.compose(world[parent],a) or a
  end
  local objects=view(vectors.objects,4,true);local wantedMeshes={}
  for i=0,vectors.objects.n-1 do
    local name=names[tonumber(objects[i*6])+1]
    if wanted[name] then for j=0,tonumber(objects[i*6+1])-1 do wantedMeshes[tonumber(objects[i*6+2])+j]={name=name,node=tonumber(objects[i*6+3])} end end
  end
  local result={}
  for i=0,read()-1 do
    local kind=read()
    if kind~=4 then
      local info={};for j=1,6 do info[j]=read() end
      local mesh={};for _,name in ipairs({'verts','tverts','tverts2','colors','norms','encodedNorms','primitives','indices','tangents'}) do mesh[name]=vector() end
      read();read()
      if kind==1 then if info[3]<0 then vector();vector() end;vector();if info[3]<0 then vector();vector();vector();vector() end end
      local inst=wantedMeshes[i]
      if inst and (kind==0 or kind==3) and not result[inst.name] then
        local vertices=view(mesh.verts,4,false,true);local indices=view(mesh.indices,mesh.indices.size)
        local primitives=view(mesh.primitives,4);local triangles={}
        for p=0,mesh.primitives.n-1 do
          local start,count,flags=tonumber(primitives[p*3]),tonumber(primitives[p*3+1]),tonumber(primitives[p*3+2]);assert(flags%4294967296<1073741824,'Unsupported cached topology')
          for j=start,start+count-1,3 do local tri={};for k=0,2 do local at=tonumber(indices[j+k])*3;tri[k+1]={tonumber(vertices[at]),tonumber(vertices[at+1]),tonumber(vertices[at+2])} end;triangles[#triangles+1]=tri end
        end
        result[inst.name]=measure(triangles,contexts and contexts[inst.name] or m.rot(world[inst.node]))
      end
    end
  end
  return result
end
function M.measure(raw,wanted,contexts) return (raw:match('^%s*<') or raw:sub(1,3)=='\239\187\191') and xml(raw,wanted,contexts) or cached(raw,wanted,contexts) end
function M.request(data,wanted,contexts)
  local directory=data.vehicleDirectory
  if type(directory)~='string' or directory:sub(1,10)~='/vehicles/' then return {} end
  local entry=cache[directory]
  if not entry then entry={contacts={},requested={}};cache[directory]=entry end
  local pending={};for name in pairs(wanted) do if not entry.requested[name] then entry.requested[name]=true;pending[name]=true end end
  if next(pending) then
    searchNotice(true)
    local paths={};local seen={}
    local directories={directory}
    for _,path in ipairs(data.directoriesLoaded or {}) do if path~=directory and path:sub(1,10)=='/vehicles/' then directories[#directories+1]=path end end
    for _,path in ipairs(directories) do for _,ext in ipairs({'*.dae','*.cdae'}) do for _,file in ipairs(FS:findFiles(path,ext,-1,true,false) or {}) do if not seen[file] then seen[file]=true;paths[#paths+1]=file end end end end
    table.sort(paths,function(a,b) local aa=a:lower():find('pedal',1,true) or a:lower():find('interior',1,true);local bb=b:lower():find('pedal',1,true) or b:lower():find('interior',1,true);if not not aa~=not not bb then return not not aa end;return a<b end)
    jobs[#jobs+1]={entry=entry,wanted=pending,contexts=contexts,paths=paths,index=1}
  end
  return entry.contacts
end
function M.step()
  local job=jobs[1];if not job then return end
  local path=job.paths[job.index];job.index=job.index+1
  if not path or not next(job.wanted) then table.remove(jobs,1);if #jobs==0 then searchNotice(false) end;return end
  local raw=binaryRead(path)
  if type(raw)~='string' then return end
  local relevant=false;for name in pairs(job.wanted) do if raw:find(name,1,true) then relevant=true;break end end
  if not relevant then return end
  local ok,result=pcall(M.measure,raw,job.wanted,job.contexts)
  if not ok then
    local converted,shape=pcall(nativeCopy,path,job.wanted,raw)
    if converted then ok,result=pcall(M.measure,shape,job.wanted,job.contexts) end
  end
  if ok then for name,contact in pairs(result) do if contact then job.entry.contacts[name]=contact;job.wanted[name]=nil;revision=revision+1 end end
  elseif log then log('W','hotw','Pedal surface unavailable in '..path..': '..tostring(result)) end
  if not next(job.wanted) then table.remove(jobs,1);if #jobs==0 then searchNotice(false) end end
end
function M.revision() return revision end
function M.clear() cache,jobs,revision={},{},revision+1;searchNotice(false);require('hotw/rigCache').cleanPedals() end
return M
