-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Capture the clean driver image, cache depth coverage and restore after native blur.
local M={}
local names={'hotwRigActor','hotwFullBodyDriver'}
local effects,owned={},{}
local swept={}
local active=false
local schedule,lastError,ground,previous
local retry=0
local count=0
local capacity=32
local prefix='HOTWMotionBlur'
local path='shaders/common/postFx/hotw/'
local feather,expansion=24,66
local previewRemaining=0
local maskSize=1
local function lookup(n)return scenetree and scenetree.findObject(n)end
local function clamp(v,a,b)return math.max(a,math.min(b,v))end
local function four(a,b,c,d)return string.format('%.9g %.9g %.9g %.9g',a,b,c,d or 0)end
local function enable(value)
  if active==value then return end
  for _,fx in ipairs(effects)do if value then fx:enable()else fx:disable()end end
  active=value
end
local function create(class,name)
  -- Require an unused private resource name.
  assert(not lookup(name),'Duplicate HOTW motion mask object: '..name)
  local obj=assert(createObject(class))
  owned[#owned+1]=obj;return obj
end
function M.clear(keepPreview)
  enable(false)
  for i=#owned,1,-1 do pcall(function()owned[i]:delete()end)end
  effects,owned={},{};swept={};schedule,ground,previous=nil,nil,nil;count=0;retry=0
  if keepPreview~=true then previewRemaining=0 end
end
function M.preview()previewRemaining=3 end
local function nativeBlur(debug)
  local fallback,fallbackName
  for _,n in ipairs({'PostFxMotionBlur','MotionBlurFX'})do
    local fx=lookup(n)
    if fx and fx:isEnabled()then return fx,n end
    if fx then fallback,fallbackName=fx,n end
  end
  if debug then return fallback,fallbackName end
end
local function configure(native,name)
  local time=tostring(native:getField('renderTime',0) or '')
  local bin=tostring(native:getField('renderBin',0) or '')
  local priority=tonumber(native:getField('renderPriority',0))or 0
  assert(time=='PFXAfterDiffuse' or time=='PFXEndOfFrame' or time=='PFXAfterBin' or time=='PFXBeforeBin','Unsupported motion blur schedule')
  local isBin=time=='PFXAfterBin' or time=='PFXBeforeBin'
  assert(not isBin or bin~='','Motion blur render bin missing')
  local key=name..time..bin..priority
  if key==schedule then return end
  M.clear(true)
  local state=create('GFXStateBlockData',prefix..'State')
  state.zDefined=true;state.zEnable=false;state.zWriteEnable=false;state.samplersDefined=true
  for _,i in ipairs({0,1,2,4})do state:setField('samplerStates',i,i>=2 and 'SamplerClampPoint'or'SamplerClampLinear')end
  state:registerObject(prefix..'State')
  for i,spec in ipairs({{'Capture','pmCaptureP.hlsl','#HOTWCleanBuffer',.125},
    {'Binary','pmBinaryP.hlsl','#HOTWMaskBuffer',-.0625},
    {'Restore','pmRestoreP.hlsl','$backBuffer',-.125}})do
    local shader=create('ShaderData',prefix..spec[1]..'Shader')
    shader.DXVertexShaderFile=path..'pmDepthV.hlsl';shader.DXPixelShaderFile=path..spec[2];shader.pixVersion=5.0
    -- Versioned definitions invalidate the native shader cache after changes.
    shader.defines='HOTW_MASK_REVISION=6'
    shader:registerObject(prefix..spec[1]..'Shader')
    local fx=create('PostEffect',prefix..spec[1])
    effects[i]=fx
    fx:setField('shader',0,prefix..spec[1]..'Shader');fx:setField('stateBlock',0,prefix..'State')
    fx:setField('texture',0,'$backBuffer');fx:setField('target',0,spec[3]);fx:setField('allowReflectPass',0,'0')
    -- A normalized 8-bit capture clips HDR scene values before restoration,
    -- exposing the protected region as a differently toned patch. Preserve
    -- scene-linear values; the native output/tonemap still runs only once.
    if i==1 then fx:setField('targetFormat',0,'GFXFormatR16G16B16A16F')end
    fx:setField('renderTime',0,time);if isBin then fx:setField('renderBin',0,bin)end
    -- Higher priorities execute first; native effect remains untouched.
    fx:setField('renderPriority',0,string.format('%.4f',priority+spec[4]))
    fx:registerObject(prefix..spec[1]);fx:disable()
    if i>=2 then
      fx:setField('texture',4,'#prepass[Depth]')
      fx:setShaderConst('$hotwMaskRawScale',.101);fx:setShaderConst('$hotwMaskGroundCutoff',.112)
      fx:setShaderConst('$hotwMaskHasTarget',0);fx:setShaderConst('$hotwMaskUseHotwGround',0)
    end
    if i==2 then
      fx:setShaderConst('$hotwMaskTolerance',.061);fx:setShaderConst('$hotwMaskUseWorldStretch',1)
    elseif i==3 then
      fx:setField('texture',1,'#HOTWCleanBuffer');fx:setField('texture',2,'#HOTWMaskBuffer')
      fx:setShaderConst('$hotwMaskFeatherPx',feather);fx:setShaderConst('$hotwMaskExpansionPx',expansion)
    end
  end
  schedule=key
end
local function upload(name,value)
  effects[2]:setShaderConst('$hotwMask'..name,value)
  effects[3]:setShaderConst('$hotwMask'..name,value)
end
local function boxOf(obj)
  if obj:isHidden() or obj:getClassName()~='StaticShape'then return end
  local b=obj:getWorldBox();if not b then return end
  local mi,ma=b.minExtents or b.min or b.pMin,b.maxExtents or b.max or b.pMax
  local box
  if mi and ma then box={mi.x,mi.y,mi.z,ma.x,ma.y,ma.z}
  elseif type(b)=='table'then box={unpack(b,1,6)}
  else box={};for n in tostring(b):gmatch('[+-]?%d*%.?%d+[eE]?[+-]?%d*')do box[#box+1]=tonumber(n)end end
  if #box~=6 then return end
  for i=1,3 do if not box[i]or not box[i+3]or box[i]~=box[i]or box[i+3]<=box[i]or box[i+3]-box[i]>120 then return end end
  return box
end
local function fit(samples)
  local n,x,y,z=0,0,0,0
  for _,p in ipairs(samples)do n=n+1;x=x+p[1];y=y+p[2];z=z+p[3]end
  if n<3 then return end
  x,y,z=x/n,y/n,z/n
  local xx,xy,yy,xz,yz=0,0,0,0,0
  for _,p in ipairs(samples)do local a,b,c=p[1]-x,p[2]-y,p[3]-z;xx=xx+a*a;xy=xy+a*b;yy=yy+b*b;xz=xz+a*c;yz=yz+b*c end
  local d=xx*yy-xy*xy;if d<.0005 then return end
  local a,b=(xz*yy-yz*xy)/d,(yz*xx-xz*xy)/d
  if math.abs(a)>2.5 or math.abs(b)>2.5 then return end
  for _,p in ipairs(samples)do if math.abs(p[3]-z-a*(p[1]-x)-b*(p[2]-y))>.188 then return end end
  return {x,y,z,a,b}
end
local function surface(box,cam,dt)
  local x,y,z=(box[1]+box[4])*.5,(box[2]+box[5])*.5,(box[3]+box[6])*.5
  if ground then ground.age=ground.age+dt end
  if not ground or ground.age>=.125 or (x-ground.x)^2+(y-ground.y)^2>.75^2 or math.abs(z-ground.z)>.75 then
    local samples={}
    if be and be.getSurfaceHeightBelow then
      local dx,dy=math.max(.7,(box[4]-box[1])*.5),math.max(.7,(box[5]-box[2])*.5)
      for i=0,3 do
        local px,py=x+(i%2==0 and -dx or dx),y+(i<2 and -dy or dy)
        local h=be:getSurfaceHeightBelow(vec3(px,py,box[6]+.25))
        if h and h>-1e9 and h<box[6]+.25 and h>=box[3]-6 then samples[#samples+1]={px,py,h}end
      end
    end
    ground={x=x,y=y,z=z,age=0,plane=fit(samples)}
  end
  local p=ground.plane
  upload('UseHotwGround',p and 1 or 0)
  if p then upload('HotwGroundOrigin',four(p[1]-cam.x,p[2]-cam.y,p[3]-cam.z));upload('HotwGroundSlope',four(p[4],p[5],0))end
end
-- Reject only boxes entirely outside one view plane. Padding keeps
-- feathered edges/motion tails and near-plane intersections protected.
local function inView(b,cam,right,forward,up,px,py,sx,sy,w,h)
  local cx,cy,cz=(b[1]+b[4])*.5-cam.x,(b[2]+b[5])*.5-cam.y,(b[3]+b[6])*.5-cam.z
  local hx,hy,hz=(b[4]-b[1])*.5+.418,(b[5]-b[2])*.5+.418,(b[6]-b[3])*.5+.418
  local function outside(x,y,z,d)return x*cx+y*cy+z*cz+math.abs(x)*hx+math.abs(y)*hy+math.abs(z)*hz+(d or 0)<0 end
  if outside(forward.x,forward.y,forward.z,-.1)then return false end
  local padding=94+feather+expansion
  local dx,dy=padding*2/w,padding*2/h
  local a=1+px+dx
  if outside(sx*right.x+a*forward.x,sx*right.y+a*forward.y,sx*right.z+a*forward.z)then return false end
  a=1-px+dx
  if outside(-sx*right.x+a*forward.x,-sx*right.y+a*forward.y,-sx*right.z+a*forward.z)then return false end
  a=1+py+dy
  if outside(sy*up.x+a*forward.x,sy*up.y+a*forward.y,sy*up.z+a*forward.z)then return false end
  a=1-py+dy
  if outside(-sy*up.x+a*forward.x,-sy*up.y+a*forward.y,-sy*up.z+a*forward.z)then return false end
  -- Closest point distance keeps large, partially visible boxes in range.
  local x,y,z=math.max(b[1]-cam.x,0,cam.x-b[4]),math.max(b[2]-cam.y,0,cam.y-b[5]),math.max(b[3]-cam.z,0,cam.z-b[6])
  return x*x+y*y+z*z<=168*168
end
local debugMask=false
local function render(dt)
  local ui=package.loaded['hotw/uiSettings']
  local preferences=ui and ui.get()
  local general=preferences and preferences.general
  -- This post effect uses one camera projection for the whole frame.
  local split=render_splitScreen and render_splitScreen.getCurrentConfiguration()
  if split or (general and (general.enabled==false or general.motionBlurMask==false))then
    enable(false);previous=nil;swept={};count=0;return
  end
  debugMask=(preferences and preferences.debug and preferences.debug.enabled and preferences.debug.mask==true)or previewRemaining>0
  maskSize=general and tonumber(general.motionBlurMaskSize)or 1
  if not maskSize or maskSize~=maskSize then maskSize=1 end
  maskSize=clamp(maskSize,.05,2)
  local native,name=nativeBlur(debugMask)
  if not native or not core_camera or not getCameraProjMatrix then enable(false);previous=nil;return end
  local boxes,nextSwept={},{}
  local function include(obj,pose)
    local b=obj and boxOf(obj)
    if not b then return end
    if pose then for i=1,3 do b[i]=math.min(b[i],pose[i]);b[i+3]=math.max(b[i+3],pose[i+3])end end
    local old=swept[obj];local history=old or {};local same=old and dt>0 and dt<.1
    if same then
      local dx,dy,dz=(b[1]+b[4]-old[1]-old[4])*.5,(b[2]+b[5]-old[2]-old[5])*.5,(b[3]+b[6]-old[3]-old[6])*.5
      same=dx*dx+dy*dy+dz*dz<9
    end
    for i=1,3 do
      local lo,hi=b[i],b[i+3]
      if same then b[i]=math.min(lo,old[i]);b[i+3]=math.max(hi,old[i+3])end
      history[i],history[i+3]=lo,hi
    end
    nextSwept[obj]=history;boxes[#boxes+1]=b
  end
  for _,n in ipairs(names)do
    local renderer=n=='hotwFullBodyDriver'and package.loaded['hotw/fullBodyRenderer']
    include(lookup(n),renderer and renderer.getMotionBounds and renderer.getMotionBounds())
  end
  local passengers=package.loaded['hotw/passengerActors']
  if passengers and passengers.maskActors then
    for actor in pairs(passengers.maskActors())do
      if actor.visible then include(actor.object,passengers.motionBounds(actor))end
    end
  end
  swept=nextSwept
  count=#boxes
  if count==0 then enable(false);previous=nil;ground=nil;return end
  local cam,q=core_camera.getPosition(),core_camera.getQuat()
  local proj=getCameraProjMatrix();local c0,c1,c2=proj:getColumn(0),proj:getColumn(1),proj:getColumn(2)
  local right,forward,up=q*vec3(1,0,0),q*vec3(0,1,0),q*vec3(0,0,1)
  local function project(x,y,z)
    local dx,dy,dz=x-cam.x,y-cam.y,z-cam.z
    local depth=dx*forward.x+dy*forward.y+dz*forward.z
    if depth<=.1 then return end
    return (c1.x+c0.x*(dx*right.x+dy*right.y+dz*right.z)/depth)*.5+.5,
      (1-c1.y-c2.y*(dx*up.x+dy*up.y+dz*up.z)/depth)*.5
  end
  local w,h=1920,1080
  if ui_imgui and ui_imgui.GetIO then local size=ui_imgui.GetIO().DisplaySize;if size and size.x>=320 and size.y>=200 then w,h=size.x,size.y end end
  -- The native blur footprint grows at higher render resolutions too.
  -- Keep a 42 px opaque guard, then fade into native blur.
  -- The fade stays outside the guard so fingers/road outlines remain clean.
  feather=clamp(24*h/1080,16,48)*maskSize;expansion=clamp(66*h/1080,44,132)*maskSize
  local visible=0
  for _,box in ipairs(boxes)do
    if inView(box,cam,right,forward,up,c1.x,c1.y,c0.x,c2.y,w,h)then visible=visible+1;boxes[visible]=box end
  end
  for i=#boxes,visible+1,-1 do boxes[i]=nil end
  count=visible
  if visible==0 then enable(false);previous=nil;ground=nil;return end
  -- Keep every visible actor protected even on unusually large seat layouts.
  -- Ordinary vehicles retain a separate depth volume for each character.
  if visible>capacity then
    local last=boxes[capacity]
    for i=capacity+1,visible do for axis=1,3 do last[axis]=math.min(last[axis],boxes[i][axis]);last[axis+3]=math.max(last[axis+3],boxes[i][axis+3])end end
    for i=visible,capacity+1,-1 do boxes[i]=nil end
    visible=capacity
  end
  configure(native,name);count=visible
  effects[3]:setShaderConst('$hotwMaskFeatherPx',feather);effects[3]:setShaderConst('$hotwMaskExpansionPx',expansion)
  effects[3]:setShaderConst('$hotwMaskDebug',debugMask and 1 or 0)
  upload('CamRight',four(right.x,right.y,right.z));upload('CamForward',four(forward.x,forward.y,forward.z));upload('CamUp',four(up.x,up.y,up.z))
  upload('Projection',four(c1.x,c1.y,c0.x,c2.y));upload('InvViewport',four(1/w,1/h,0))
  upload('HotwCount',count)
  local union={unpack(boxes[1])};local minU,minV,maxU,maxV=1,1,0,0;local full=false
  for i,b in ipairs(boxes)do
    effects[2]:setShaderConst('$hotwMaskMin'..(i+8),four(b[1]-cam.x,b[2]-cam.y,b[3]-cam.z))
    effects[2]:setShaderConst('$hotwMaskMax'..(i+8),four(b[4]-cam.x,b[5]-cam.y,b[6]-cam.z))
    for j=1,3 do union[j]=math.min(union[j],b[j]);union[j+3]=math.max(union[j+3],b[j+3])end
    for xi=0,1 do for yi=0,1 do for zi=0,1 do
      local u,v=project(b[xi==0 and 1 or 4],b[yi==0 and 2 or 5],b[zi==0 and 3 or 6])
      if not u then full=true else minU=math.min(minU,u);minV=math.min(minV,v);maxU=math.max(maxU,u);maxV=math.max(maxV,v)end
    end end end
  end
  if full then minU,minV,maxU,maxV=0,0,1,1 end
  local x,y,z=(union[1]+union[4])*.5,(union[2]+union[5])*.5,(union[3]+union[6])*.5
  local dx,dy,span=0,0,0
  if previous and dt>.0001 and dt<.25 then
    local distance=((x-previous[1])^2+(y-previous[2])^2+(z-previous[3])^2)^.5
    if distance/dt<300 then
      local u,v=project(x,y,z);local a,b=project(unpack(previous))
      if u and a then
        local vx,vy=(u-a)*w/dt,(v-b)*h/dt;local speed=(vx*vx+vy*vy)^.5
        if speed>=3 and speed<15000 then dx,dy,span=vx/speed,vy/speed,clamp(speed*.023,0,90)end
      end
    end
  end
  previous=previous or {};previous[1],previous[2],previous[3]=x,y,z
  effects[2]:setShaderConst('$hotwMaskWorldDirHotw',four(dx,dy,0));effects[2]:setShaderConst('$hotwMaskWorldExtHotw',four(span,span,0))
  local margin=span+feather+expansion+4
  upload('HotwRect',four(clamp(minU-margin/w,0,1),clamp(minV-margin/h,0,1),clamp(maxU+margin/w,0,1),clamp(maxV+margin/h,0,1)))
  surface(union,cam,math.min(dt,.25));upload('HasTarget',1);enable(true)
end
function M.update(dt)
  dt=math.max(0,dt or 0);previewRemaining=math.max(0,previewRemaining-dt)
  retry=math.max(0,retry-dt);if retry>0 then return end
  local ok,err=pcall(render,dt)
  if not ok then
    enable(false);retry=1
    if lastError~=tostring(err)then lastError=tostring(err);log('E','hotw','Motion blur mask: '..lastError)end
  else lastError=nil end
end
function M.diagnostics()return {active=active,actors=count,schedule=schedule,error=lastError,ground=ground and ground.plane~=nil,overlay=debugMask,preview=previewRemaining>0,previewRemaining=previewRemaining,size=maskSize,livePose=true,feather=feather,expansion=expansion,roadEdgeProtection=true}end
return M
