from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local disk={['/settings/hotw/wheels.json']='profile',
 ['/settings/hotw/rig-cache/readme.txt']='keep',
 ['/settings/hotw/rig-cache/driver-1-1.dae']='old',
 ['/settings/hotw/rig-cache/driver-1-1_actor.cs']='old',
 ['/temp/settings/hotw/rig-cache/driver-1-1.cdae']='old'}
FS={directoryCreate=function() end,
findFiles=function(_,folder) local r={} for p in pairs(disk) do if p:sub(1,#folder)==folder then r[#r+1]=p end end return r end,
removeFile=function(_,p) disk[p]=nil end}
function writeFile(p,v) disk[p]=v end
function readFile(p) return disk[p] end
local cache=require('hotw/rigCache')
local current
for i=1,100 do
 local next=cache.write('new-'..i,current)
 if current then assert(disk[current],'Do not remove a loaded shape during preparation') end
 cache.clean(next); current=next
 local count=0
 for p in pairs(disk) do if cache.owned(p) then count=count+1 end end
 assert(count==1,'Unbounded cache growth')
end
assert(disk['/settings/hotw/wheels.json']=='profile')
assert(disk['/settings/hotw/rig-cache/readme.txt']=='keep')
assert(not disk['/temp/settings/hotw/rig-cache/driver-1-1.cdae'])
cache.clean(); assert(not disk[current])
''')
print('PASS: 100 cache swaps stay bounded; legacy/imported files removed; profiles and unrelated files preserved.')
