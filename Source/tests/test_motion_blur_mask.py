# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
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
local foreign={enabled=true}
registry.PMDepthMask020RestoreFx=foreign;registry.HOTWDepthMask020RestoreFx=foreign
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
assert(capture.fields.targetFormat0=='GFXFormatR16G16B16A16F','HDR clean capture loses scene-linear range')
ui_imgui={GetIO=function()return {DisplaySize={x=3840,y=2160}}end}
m.update(.016)
assert(m.diagnostics().expansion==132 and m.diagnostics().feather==48,'4K feather did not scale')
assert(m.diagnostics().expansion-m.diagnostics().feather==84,'4K opaque guard shrank')
ui_imgui.GetIO=function()return {DisplaySize={x=1280,y=720}}end
m.update(.016)
assert(m.diagnostics().expansion==44 and m.diagnostics().feather==16,'Small viewport feather is unbounded')
assert(m.diagnostics().expansion-m.diagnostics().feather==28,'Small viewport opaque guard shrank')
ui_imgui=nil;m.update(.016)
assert(m.diagnostics().expansion==66 and m.diagnostics().feather==24 and m.diagnostics().roadEdgeProtection,'Default feather missing')
assert(m.diagnostics().expansion-m.diagnostics().feather==42,'Default opaque road guard shrank')
local prefs={debug={enabled=false,mask=true}}
package.loaded['hotw/uiSettings']={get=function()return prefs end}
for _,key in ipairs({'enabled','motionBlurMask'})do
 prefs.general={enabled=true,motionBlurMask=true};prefs.general[key]=false
 m.update(.016);assert(not m.diagnostics().active and native.enabled,'Disable option modified native blur or kept mask active')
 prefs.general[key]=true;m.update(.016);assert(m.diagnostics().active and made==8,'Re-enable rebuilt/leaked resources')
end
local tip=2
package.loaded['hotw/fullBodyRenderer']={getMotionBounds=function()return {tip,0,.5,tip+.1,1,2}end}
m.update(.016)
assert(binary.constants['$hotwMaskMax9']:find('2.1',1,true),'Live hand outside static box was not protected')
tip=1;m.update(.016)
assert(binary.constants['$hotwMaskMax9']:find('2.1',1,true),'One-frame travel footprint lost')
m.update(.016)
assert(not binary.constants['$hotwMaskMax9']:find('2.1',1,true),'Travel footprint grew recursively')
assert(restore.constants['$hotwMaskDebug']==0,'Overlay ignored master debug switch')
prefs.debug.enabled=true;native:disable();m.update(.016)
assert(m.diagnostics().active and restore.constants['$hotwMaskDebug']==1,'Cannot inspect mask with blur off')
prefs.debug.mask=false;m.update(.016);assert(not m.diagnostics().active,'Debug mask leaked into normal gameplay')
native:enable();package.loaded['hotw/fullBodyRenderer']=nil;m.update(.016)
-- The 5% floor reaches both shaders without enabling persistent debug.
prefs.debug.enabled=false;prefs.debug.mask=false
prefs.general.motionBlurMaskSize=.05;m.preview();m.update(0)
local function near(a,b)return math.abs(a-b)<1e-8 end
assert(m.diagnostics().size==.05 and near(m.diagnostics().expansion,3.3) and near(m.diagnostics().feather,1.2),'5% mask margin not applied')
assert(near(restore.constants['$hotwMaskExpansionPx'],3.3) and near(restore.constants['$hotwMaskFeatherPx'],1.2),'5% shader constants not uploaded')
assert(m.diagnostics().preview and m.diagnostics().overlay and not prefs.debug.enabled and not prefs.debug.mask,'5% preview depends on or changes debug switches')
prefs.general.motionBlurMaskSize=.01;m.update(0)
assert(m.diagnostics().size==.05 and near(m.diagnostics().expansion,3.3),'Runtime allowed a margin below 5%')
m.update(3.01);assert(not m.diagnostics().preview and not m.diagnostics().overlay,'5% preview did not expire independently')
prefs.debug.enabled=true
-- Size affects the protected margin; preview time is real time and does not
-- rewrite either debug preference, including while native blur is off.
prefs.general.motionBlurMaskSize=.5;m.preview();m.update(0)
assert(m.diagnostics().expansion==33 and m.diagnostics().feather==12,'Smaller mask margin not applied')
assert(restore.constants['$hotwMaskDebug']==1 and m.diagnostics().preview,'Size preview did not appear')
assert(prefs.debug.enabled==true and prefs.debug.mask==false,'Preview changed debug preferences')
m.update(2);m.preview();m.update(2.9);assert(m.diagnostics().preview,'Preview did not restart while adjusting')
m.update(.2);assert(not m.diagnostics().preview and restore.constants['$hotwMaskDebug']==0,'Temporary overlay stayed visible')
prefs.debug.mask=true;m.preview();m.update(4)
assert(restore.constants['$hotwMaskDebug']==1 and not m.diagnostics().preview,'Preview timeout hid persistent debug')
prefs.debug.mask=false;prefs.general.motionBlurMaskSize=2;m.update(0)
assert(m.diagnostics().expansion==132 and m.diagnostics().feather==48,'Larger mask margin not applied')
native:disable();m.preview();m.update(0);assert(m.diagnostics().active,'Size preview requires native blur to be enabled')
m.update(4);assert(not m.diagnostics().active,'Preview kept effects active after timing out')
native:enable();prefs.general.motionBlurMaskSize=1;m.update(.016)
assert(tonumber(capture.fields.renderPriority0)>50 and tonumber(binary.fields.renderPriority0)<50 and tonumber(binary.fields.renderPriority0)>tonumber(restore.fields.renderPriority0),'Wrong pass ordering')
assert(restore.fields.texture1=='#HOTWCleanBuffer'and restore.fields.texture2=='#HOTWMaskBuffer')
assert(binary.constants['$hotwMaskHotwCount']==1 and not binary.constants['$hotwMaskCarCount'])
for i=1,240 do movement=movement+.001;m.update(1/120)end
assert(made==8,'Per-frame allocation of engine resources')
assert(rays<100 and m.diagnostics().ground,'Ground sampling must be cached')
assert(native.enabled and native.fields.renderPriority0=='50','Native blur modified')
actor.hidden=true;m.update(.016);assert(not m.diagnostics().active and enabled==1)
actor.hidden=false;m.update(.016);assert(m.diagnostics().active and made==8)
local oldCamera=camera
camera=vec3(0,10,1);m.update(.016);assert(not m.diagnostics().active,'Behind-camera actor kept GPU passes awake')
camera=vec3(100,-3,1);m.update(.016);assert(not m.diagnostics().active,'Offscreen actor kept GPU passes awake')
camera=vec3(0,.4,1);m.update(.016);assert(m.diagnostics().active,'Near-plane intersection was culled')
camera=oldCamera;m.update(.016);assert(m.diagnostics().active and made==8,'Visible actor did not reuse GPU resources')
native:disable();m.update(.016);assert(not m.diagnostics().active and enabled==0)
native:enable();m.update(.016);assert(m.diagnostics().active)
native:setField('renderPriority',0,'60');m.update(.016);assert(m.diagnostics().active and made==15,'Changed native schedule not rebound')
registry.hotwRigActor=actor;m.update(.016);assert(m.diagnostics().actors==2)
registry.hotwRigActor=nil;registry.hotwFullBodyDriver=nil;m.update(.016);assert(not m.diagnostics().active)
m.clear();m.clear();assert(enabled==1 and registry.unrelatedVehicle==actor and registry.PostFxMotionBlur==native)
assert(registry.PMDepthMask020RestoreFx==foreign and registry.HOTWDepthMask020RestoreFx==foreign and foreign.enabled,'Foreign mask resources modified')
for n in pairs(registry)do assert(not n:match('^HOTWMotionBlur'),'Owned resource leaked')end
registry.hotwFullBodyDriver=actor;m.update(.016);assert(m.diagnostics().active,'Mission restart did not re-create effects')
m.clear()
-- Private dynamic passenger names come from their owner, not a scene scan.
registry.hotwFullBodyDriver=nil
local seatA={visible=true,object=actor};local seatB={visible=true,object=actor}
local passengerSet={[seatA]=true,[seatB]=true}
package.loaded['hotw/passengerActors']={maskActors=function()return passengerSet end,motionBounds=function()return {-.8,0,.5,.8,1,2}end}
m.update(.016);assert(m.diagnostics().active and m.diagnostics().actors==2,'Rear passengers missing without driver in view')
registry.hotwFullBodyDriver=actor;m.update(.016);assert(m.diagnostics().actors==3,'Passenger volumes stop after driver')
local constants=registry.HOTWMotionBlurBinary.constants
assert(constants['$hotwMaskMin11']and constants['$hotwMaskMax11'],'Third volume not uploaded')
seatA.visible=false;m.update(.016);assert(m.diagnostics().actors==2,'Hidden passenger stayed in mask')
passengerSet[seatB]=nil;registry.hotwFullBodyDriver=nil;m.update(.016);assert(not m.diagnostics().active,'Removed passenger stayed in mask')
m.clear()
registry.hotwFullBodyDriver=actor;m.preview();m.update(0)
assert(m.diagnostics().preview and m.diagnostics().overlay,'Initial resource setup cancelled preview')
m.clear();assert(not m.diagnostics().preview,'Mission teardown retained a pending preview')
''')
shader=(root/'mod/shaders/common/postFx/hotw/pmDepthCommon.hlsl').read_text()
assert 'EnvTraffic' not in shader and 'group==' not in shader
assert 'CarCount' not in shader and 'HeliCount' not in shader
coverage=(root/'mod/shaders/common/postFx/hotw/pmCachedCoverage.hlsl').read_text()
assert 'if (c>=0.999) return c;' in coverage,'Feather must not weaken core hand coverage'
assert 'smoothstep(inner,hotwMaskExpansionPx,high)' in coverage,'Fade needs refined distance, not the coarse ring index'
restore=(root/'mod/shaders/common/postFx/hotw/pmRestoreP.hlsl').read_text()
assert 'PMCachedCoverage(uv,PMHotwPixelIsRoad(uv))' in restore,'Road needs the tight silhouette guard'
assert 'if (PMHotwPixelIsRoad(uv)) return blurred' not in restore,'Blanket road veto leaves exterior motion tails'
view=(root/'mod/ui/ui-vue/mods/hotw/CalibrationMain.vue').read_text(encoding='utf-8')
assert 'motionBlurMaskSize??1)*100)" min="5" max="200" step="1"' in view,'Mask slider cannot select 5%'
print('PASS: HOTW-only mask, native pass ordering, cached ground, visibility, blur toggle, resource lifecycle, no native settings changes')
