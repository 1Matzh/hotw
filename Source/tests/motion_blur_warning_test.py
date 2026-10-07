"""Notification policy without changing game settings."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Source/tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("""
values={PostFXMotionBlurEnabled=true,PostFXMotionBlurStrength=.3}
notifications={}
settings={getValue=function(key) return values[key] end}
guihooks={trigger=function(name,value) assert(name=='toastrMsg');notifications[#notifications+1]=value end}
""")
lua.globals().warning=lua.execute((ROOT/'Source/mod/lua/common/hotw/motionBlurWarning.lua').read_text())
lua.execute("""
warning.update(1,false);assert(#notifications==0,'No warning before driver is visible')
warning.update(1,true);assert(#notifications==1)
for i=1,20 do warning.update(1,true) end
assert(#notifications==1,'Do not spam repeated frames/vehicles')
values.PostFXMotionBlurStrength=.1;warning.update(1,true);assert(#notifications==1)
values.PostFXMotionBlurStrength=0;warning.update(1,true);assert(not warning.state().enabled)
values.PostFXMotionBlurStrength=.3;warning.update(1,true);assert(#notifications==2)
values.PostFXMotionBlurEnabled=false;warning.update(1,true);assert(not warning.state().enabled)
values.PostFXMotionBlurEnabled=true;warning.update(.5,true);assert(#notifications==2)
warning.update(.5,true);assert(#notifications==3)
warning.clearSession();warning.update(1,true);assert(#notifications==4)
assert(values.PostFXMotionBlurEnabled==true and values.PostFXMotionBlurStrength==.3,'Never change the player settings')
assert(notifications[1].type=='warning' and notifications[1].config.closeButton)
assert(notifications[1].title=='Hands on the Wheel: Warnings','Use the generic warning title')
""")
print('PASS: motion blur detection, zero strength, visible driver, deduplication, re-enable, settings unchanged.')
