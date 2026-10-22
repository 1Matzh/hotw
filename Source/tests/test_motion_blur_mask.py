"""HOTW-only mask scheduling, visibility, teardown and unchanged native blur."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local registry={};local made=0;local enabled=0;local rays=0;local movement=0
function log(_,_,message)error(message)end
local V={};V.__index=V
function vec3(x,y,z)return setmetatable({x=x,y=y,z=z},V)end
local camera=vec3(0,-3,1)
core_camera={getPosition=function()return camera end,getQuat=function()return setmetatable({},{__mul=function(_,v)return v end})end}
function getCameraProjMatrix()return {getColumn=function(_,i)return ({vec3(1,0,0),vec3(0,0,0),vec3(0,1,0)})[i+1]end}end
scenetree={findObject=function(n)return registry[n]end}
function createObject(class)
 made=made+1
 local o={fields={},constants={},enabled=false,class=class}
 function o:registerObject(n)
  if self.class=='ShaderData'then assert(self.DXVertexShaderFile and self.DXPixelShaderFile and self.pixVersion,'Shader must be configured before registration')end
  self.name=n;registry[n]=self
 end
 function o:setField(k,i,v)self.fields[k..i]=v end
 function o:getField(k,i)return self.fields[k..i]end
 function o:setShaderConst(k,v)self.constants[k]=v end
 function o:enable()if not self.enabled then enabled=enabled+1 end;self.enabled=true end
 function o:disable()if self.enabled then enabled=enabled-1 end;self.enabled=false end
 function o:isEnabled()return self.enabled end
 function o:delete()self:disable();registry[self.name]=nil end
 return o
end
be={getSurfaceHeightBelow=function(_,v)rays=rays+1;return 0 end}
local actor={hidden=false}
function actor:isHidden()return self.hidden end
function actor:getClassName()return 'StaticShape'end
function actor:getWorldBox()return {minExtents=vec3(movement-.5,0,.5),maxExtents=vec3(movement+.5,1,2)}end
local native=createObject('PostEffect');native:registerObject('PostFxMotionBlur')
native:setField('renderTime',0,'PFXAfterDiffuse');native:setField('renderPriority',0,'50');native:setField('renderBin',0,'');native:enable()
local m=require('hotw/motionBlurMask')
m.update(.016);assert(made==1 and not m.diagnostics().active,'Mask allocated without HOTW')
registry.unrelatedVehicle=actor;registry.hotwFullBodyDriver=actor
m.update(.016);assert(m.diagnostics().active and m.diagnostics().actors==1 and made==8)
local capture,binary,restore=registry.HOTWMotionBlurCapture,registry.HOTWMotionBlurBinary,registry.HOTWMotionBlurRestore
assert(tonumber(capture.fields.renderPriority0)>50 and tonumber(binary.fields.renderPriority0)<50 and tonumber(binary.fields.renderPriority0)>tonumber(restore.fields.renderPriority0),'Wrong pass ordering')
assert(restore.fields.texture1=='#HOTWCleanBuffer'and restore.fields.texture2=='#HOTWMaskBuffer')
assert(binary.constants['$hotwMaskHotwCount']==1 and not binary.constants['$hotwMaskCarCount'])
for i=1,240 do movement=movement+.001;m.update(1/120)end
assert(made==8,'Per-frame allocation of engine resources')
assert(rays<100 and m.diagnostics().ground,'Ground sampling must be cached')
assert(native.enabled and native.fields.renderPriority0=='50','Native blur modified')
actor.hidden=true;m.update(.016);assert(not m.diagnostics().active and enabled==1)
actor.hidden=false;m.update(.016);assert(m.diagnostics().active and made==8)
native:disable();m.update(.016);assert(not m.diagnostics().active and enabled==0)
native:enable();m.update(.016);assert(m.diagnostics().active)
native:setField('renderPriority',0,'60');m.update(.016);assert(m.diagnostics().active and made==15,'Changed native schedule not rebound')
registry.hotwRigActor=actor;m.update(.016);assert(m.diagnostics().actors==2)
registry.hotwRigActor=nil;registry.hotwFullBodyDriver=nil;m.update(.016);assert(not m.diagnostics().active)
m.clear();m.clear();assert(enabled==1 and registry.unrelatedVehicle==actor and registry.PostFxMotionBlur==native)
for n in pairs(registry)do assert(not n:match('^HOTWMotionBlur'),'Owned resource leaked')end
registry.hotwFullBodyDriver=actor;m.update(.016);assert(m.diagnostics().active,'Mission restart did not re-create effects')
m.clear()
''')
shader=(root/'mod/shaders/common/postFx/hotw/pmDepthCommon.hlsl').read_text()
assert 'EnvTraffic' not in shader and 'group==' not in shader
assert 'CarCount' not in shader and 'HeliCount' not in shader
print('PASS: HOTW-only mask, native pass ordering, cached ground, visibility, blur toggle, resource lifecycle, no native settings changes')
