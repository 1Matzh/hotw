-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local templates,actors={},{}
local serial=0
local root='/temp/hotw/passengers/'
local poseColumn
local rotationEpsilon,positionEpsilon=1e-5,1e-4
local m=require('hotw/clipIK').rigMath
local poseModule=require('hotw/passengerPose')
local function transform(a,matrix)
  local column=poseColumn
  if not column then column=vec3();poseColumn=column end
  for i=0,2 do column.x,column.y,column.z=a[i+1],a[i+5],a[i+9];matrix:setColumn(i,column)end
  local q=quat(matrix:toQuatF()):toTorqueQuat()
  return string.format('%.9g %.9g %.9g %.9g %.9g %.9g %.9g',a[4],a[8],a[12],q.x,q.y,q.z,math.rad(q.w))
end
local function stem(folder)
  serial=serial+1;return (folder or root)..'passenger-'..os.time()..'-'..serial,serial
end
local function template(character)
  if templates[character.id]then return templates[character.id]end
  local spec,locals,base=poseModule.prepare(character)
  FS:directoryCreate(root,true)
  local path=stem()
  assert(writeFile(path..'.dae',require('hotw/fullBodyRig').shape(character.model,character.nativeReady))~=false)
  local asset=require('hotw/rigCache').nativeShape(path..'.dae')
  loadJsonMaterialsFile(character.materials)
  local value={asset=asset,spec=spec,base=base,meshes=assert(jsonReadFile(character.meshes)).meshes}
  templates[character.id]=value;return value
end
function M.create(character,seat,cache)
  local value=template(character)
  cache=cache or require('hotw/rigCache')
  local folder=cache.passengerDirectory()
  FS:directoryCreate(folder,true)
  local path,number=stem(folder)
  local suffix=os.time()..'_'..number
  local definition,constructor,name='hotwPassengerData_'..suffix,'hotwPassengerShape_'..suffix,'hotwPassenger_'..suffix
  local asset=path..'_native.cdae'
  -- A private binary instance isolates each seat's live head/leg transforms.
  -- The character is compiled once; seat instances copy the compiled asset.
  assert(writeFile(asset,assert(readFile(value.asset)))~=false)
  local code=[[function hotwApplyPassengerPose(%shape,%actor) {
    %ok=true;
    for (%i=0;%i<%actor.getFieldValue("hotwDirtyCount",0);%i++) {
      %ok=%shape.setNodeTransform(%actor.getFieldValue("hotwDirtyBone" @ %i,0),%actor.getFieldValue("hotwDirtyPose" @ %i,0),false)&&%ok;
    }
    %actor.setFieldValue("hotwPoseValid",%ok,0);
  }
  function hotwInspectPassengerPose(%shape,%actor) {
    %actor.setFieldValue("hotwNativePose",%shape.getNodeTransform(%actor.getFieldValue("hotwInspectBone",0),true),0);
  }
  ]]
  code=code..'datablock StaticShapeData('..definition..'){shapeFile="'..asset..'";};singleton TSShapeConstructor('..constructor..'){baseShape="'..asset..'";};'
    ..'new StaticShape('..name..'){dataBlock='..definition..';position="0 0 -10000";scale="1 1 1";};'
  assert(writeFile(path..'_actor.cs',code)~=false);TorqueScriptLua.exec(path..'_actor.cs')
  local object=assert(scenetree.findObject(name));object.canSave=false;object:setHidden(true)
  if scenetree.MissionGroup then scenetree.MissionGroup:add(object.obj)end
  local actor={object=object,character=character.id,visible=false,definition=assert(scenetree.findObject(definition)),constructor=assert(scenetree.findObject(constructor)),
    template=value,spec=value.spec,base=value.base,out=deepcopy(value.base),locals={},previous={},matrix=MatrixF(true),worldMatrix=MatrixF(true),worldColumn=vec3(),worldTransform={},transformWrites=0,tick=false,
    physics=require('hotw/headPhysics').new(),look=require('hotw/headLook').new(),eyes=require('hotw/eyeLook').new(number),nodeWrites=0,updates=0,
    poseScript=path..'_pose.cs',inspectScript=path..'_inspect.cs',cache=cache,path=path}
  actor.animation=require('hotw/passengerAnimation').new(value.spec,value.base,number)
  actor.aimSpec={names=value.spec.names,rest=value.base}
  actor.aimPose={};for i,a in ipairs(value.base)do actor.aimPose[i]=a end
  actor.dynamic=actor.animation.dynamic
  actor.poseCommand='hotwApplyPassengerPose('..constructor..','..name..');'
  actor.poseEval=TorqueScript and TorqueScript.eval
  if not actor.poseEval then assert(writeFile(actor.poseScript,actor.poseCommand)~=false)end
  assert(writeFile(actor.inspectScript,'hotwInspectPassengerPose('..constructor..','..name..');')~=false)
  assert(object:playThread(0,'hotw_pose')==true,'Passenger pose sequence unavailable');object:setThreadTimeScale(0,0)
  actors[actor]=true;return actor
end
local function updatePose(actor,vehicle,data,origin,rotation,animation,dt,dtReal,view)
  local inverse=rotation:inversed();local base,out,spec=actor.base,actor.out,actor.spec
  local head,neck=spec.names['motion.head'],spec.names['motion.neck']
  local up=inverse*vehicle:getDirectionVectorUp();local front=inverse*vehicle:getDirectionVector()
  local camera=inverse*(core_camera.getPosition(view)-origin)
  local direction=actor.look.direction(false,nil,camera,m.pos(base[head]))
  direction=actor.look.select(direction,front,up,animation.headMovement,animation.headStraight)
  local look=actor.look.update(direction,dtReal or dt,vehicle:getID(),animation.headStraight and 0 or animation.headTilt)
  look.up=animation.headStraight and {up.x,up.y,up.z}or nil
  look.tilt=animation.headStraight and math.rad(animation.headTilt)or nil
  actor.look.apply(actor.aimSpec,actor.aimPose,look)
  actor.animation.apply(out,actor.aimPose,dt)
  local physics=actor.physics.update(vehicle,data,inverse,dt,animation.headPhysics,false)
  actor.physics.apply(spec,out,physics)
  actor.eyes.apply(spec,out,camera,nil,animation.headMovement,dtReal or dt,vehicle:getID(),dt,animation.eyes)
  local renderLocals,renderNodes
  if spec.skin then renderLocals=require('hotw/humanoidSkin').pose(spec,out);renderNodes=spec.skin.nodes end
  local count=0
  local indices=not renderNodes and actor.initialized and actor.dynamic or nil
  for index=1,indices and #indices or #(renderNodes or spec.nodes)do
    local i=indices and indices[index]or index;local bone=(renderNodes or spec.nodes)[i]
    local a=renderLocals and renderLocals[i]or(bone.parent>0 and m.relative(out[bone.parent],out[i],actor.locals[i])or out[i]);actor.locals[i]=a
    local last=actor.previous[i];local changed=not last
    if last then for n=1,12 do if math.abs(last[n]-a[n])>1e-6 then changed=true;break end end end
    if changed then
      actor.object:setField('hotwDirtyBone'..count,0,bone.id)
      actor.object:setField('hotwDirtyPose'..count,0,transform(a,actor.matrix));count=count+1
      last=last or {};actor.previous[i]=last;for n=1,12 do last[n]=a[n]end
    end
  end
  if count>0 then
    actor.object:setField('hotwDirtyCount',0,tostring(count))
    if actor.poseEval then actor.poseEval(actor.poseCommand)else TorqueScriptLua.exec(actor.poseScript)end
    assert(actor.object:getField('hotwPoseValid',0)=='1','Native passenger pose rejected')
    actor.tick=not actor.tick;actor.object:setThreadPosition(0,actor.tick and .25 or .75)
    actor.nodeWrites=actor.nodeWrites+count;actor.updates=actor.updates+1
  end
  actor.initialized=true
end
function M.baseLegError(actor)
  local error=0
  for _,side in ipairs({'L','R'})do
    local leg=actor.spec.legs[side]
    for _,i in ipairs({leg.hip,leg.knee,leg.ankle,leg.toe})do for n=1,16 do error=math.max(error,math.abs(actor.out[i][n]-actor.spec.rest[i][n]))end end
  end
  return error
end
function M.fixedFootPose(actor)
  local result={}
  for _,side in ipairs({'L','R'})do
    local leg=actor.spec.legs[side]
    result[side]={};for _,i in ipairs({leg.hip,leg.knee,leg.ankle,leg.toe})do
      local a={};for n=1,16 do a[n]=actor.out[i][n]end;result[side][#result[side]+1]=a
    end
  end
  return result
end
function M.draw(actor,position,rotation,vehicle,data,seat,options,dt,dtReal,camera,player)
  local v=options.visibility
  local head=v.head and not((camera or require('hotw/cameraPolicy')).isSeatInterior(seat.id))
  local visible=head or v.upperBody or v.lowerBody or v.hands or v.arms
  if not visible then M.hide(actor);return end
  local view=core_camera.getContextIdForPlayer and core_camera.getContextIdForPlayer(player or 0)
  updatePose(actor,vehicle,data,position,rotation,options.animation,dt or 0,dtReal,view)
  local x,y,z,w=rotation.x,rotation.y,rotation.z,-rotation.w
  local a,b,c=1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)
  local d,e,f=2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)
  local g,h,j=2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)
  -- Accumulate sub-millimetre chassis jitter without invalidating scene bounds.
  -- Skeletal animation and gaze still update every rendered frame.
  local last=actor.worldTransform
  if not last[1]or math.abs(last[1]-a)>rotationEpsilon or math.abs(last[2]-b)>rotationEpsilon or math.abs(last[3]-c)>rotationEpsilon
    or math.abs(last[4]-d)>rotationEpsilon or math.abs(last[5]-e)>rotationEpsilon or math.abs(last[6]-f)>rotationEpsilon
    or math.abs(last[7]-g)>rotationEpsilon or math.abs(last[8]-h)>rotationEpsilon or math.abs(last[9]-j)>rotationEpsilon
    or math.abs(last[10]-position.x)>positionEpsilon or math.abs(last[11]-position.y)>positionEpsilon or math.abs(last[12]-position.z)>positionEpsilon then
    local matrix,column=actor.worldMatrix,actor.worldColumn
    column.x,column.y,column.z=a,d,g;matrix:setColumn(0,column)
    column.x,column.y,column.z=b,e,h;matrix:setColumn(1,column)
    column.x,column.y,column.z=c,f,j;matrix:setColumn(2,column)
    matrix:setColumn(3,position);actor.object:setTransform(matrix);actor.object:setPosition(position)
    last[1],last[2],last[3],last[4],last[5],last[6],last[7],last[8],last[9]=a,b,c,d,e,f,g,h,j
    last[10],last[11],last[12]=position.x,position.y,position.z
    actor.transformWrites=actor.transformWrites+1
  end
  local key=tostring(head)..tostring(v.upperBody)..tostring(v.lowerBody)..tostring(v.hands)..tostring(v.arms)
  if actor.visibilityKey~=key then
    for _,mesh in ipairs(actor.template.meshes)do
      local name=mesh.name;local show=v.upperBody
      if name:find('gloves_',1,true)then show=v.hands
      elseif name:find('sleeves_',1,true)then show=v.arms
      elseif name:find('head_',1,true)then show=head
      elseif name:find('lowerbody',1,true)then show=v.lowerBody
      elseif name:find('neck_cover',1,true)then show=false end
      actor.object:setMeshHidden(name,not show)
    end
    actor.visibilityKey=key
  end
  actor.visible=visible
  if actor.hidden~=not actor.visible then actor.object:setHidden(not actor.visible);actor.hidden=not actor.visible end
  actor.position=position;actor.rotation=rotation
end
-- Read-only actor set for the mask; removed/hidden seats are never targets.
function M.maskActors()return actors end
function M.motionBounds(actor)
  if not actor.visible or not actor.position then return end
  local q,o=actor.rotation,actor.position
  local x,y,z,w=q.x,q.y,q.z,q.w
  local a,b,c=1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)
  local d,e,f=2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)
  local g,h,j=2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)
  local lx,ly,lz,hx,hy,hz=math.huge,math.huge,math.huge,-math.huge,-math.huge,-math.huge
  for _,p in ipairs(actor.spec.skin.out)do
    local px,py,pz=p[4],p[8],p[12]
    local wx,wy,wz=o.x+a*px+b*py+c*pz,o.y+d*px+e*py+f*pz,o.z+g*px+h*py+j*pz
    lx,ly,lz=math.min(lx,wx),math.min(ly,wy),math.min(lz,wz)
    hx,hy,hz=math.max(hx,wx),math.max(hy,wy),math.max(hz,wz)
  end
  local box=actor.motionBox or {};actor.motionBox=box
  box[1],box[2],box[3],box[4],box[5],box[6]=lx-.12,ly-.12,lz-.12,hx+.12,hy+.12,hz+.12
  return box
end
function M.hide(actor)if actor and actor.visible then actor.object:setHidden(true);actor.hidden=true;actor.visible=false;actor.physics.reset();actor.look.reset()end end
function M.remove(actor)
  if actor and actors[actor] then
    actor.object:delete();actor.definition:delete();actor.constructor:delete();actors[actor]=nil
    actor.cache.removePassenger(actor.path)
  end
end
function M.hideAll()for actor in pairs(actors)do M.hide(actor)end end
function M.clear()
  for actor in pairs(actors)do M.remove(actor)end
  templates={};require('hotw/rigCache').cleanPassengers()
end
function M.inspect(actor,bone)
  actor.object:setField('hotwInspectBone',0,bone);TorqueScriptLua.exec(actor.inspectScript)
  return actor.object:getField('hotwNativePose',0)
end
function M.diagnostics()
  local count,visible,models=0,0,0
  for actor in pairs(actors)do count=count+1;if actor.visible then visible=visible+1 end end
  for _ in pairs(templates)do models=models+1 end
  return {actors=count,visible=visible,models=models}
end
return M
