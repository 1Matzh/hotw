# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Exact hue math and material-domain isolation, including shared atlases."""
from pathlib import Path
import sys,json,colorsys
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
math=lua.eval("require('hotw/colorMath')")
rng=np.random.default_rng(39)
for mode in ['hue','colorize']:
 for _ in range(500):
  rgb=rng.integers(0,256,3).tolist();hue=float(rng.uniform(0,360));strength=float(rng.random());light=float(rng.uniform(-1,1))
  value=lua.table_from(dict(mode=mode,hue=hue,strength=strength,lightness=light))
  h,l,s=colorsys.rgb_to_hls(*(c/255 for c in rgb))
  target=np.array(colorsys.hls_to_rgb(hue/360 if mode=='colorize' else (h+hue/360)%1,l,1 if mode=='colorize' else s))*255
  expected=np.array(rgb)+(target-rgb)*strength
  expected=expected+(255-expected)*light if light>0 else expected*(1+light)
  expected=np.floor(expected+.5)
  np.testing.assert_allclose(math.pixel(*rgb,value),expected,atol=0)
  np.testing.assert_allclose(math.prepare(value)(*rgb),expected,atol=0)
domains=json.loads((root/'mod/hotw/characterColors.json').read_text())['characters']
for character,entries in domains.items():
 names=set()
 for e in entries:
  assert e['group'] in ('clothing','skin') and e['material'].startswith('hotw_')
  assert e['material'] not in names;names.add(e['material'])
  assert (root/'mod'/e['source'].lstrip('/')).exists()
  assert (root/'mod'/e['map'].lstrip('/')).exists()
brian={x['material']:x for x in domains['brian']}
assert brian['hotw_character_brian_0']['source']==brian['hotw_character_brian_4']['source']
assert brian['hotw_character_brian_0']['group']=='clothing' and brian['hotw_character_brian_4']['group']=='skin'
assert 'hotw_character_james_bond_2' not in {x['material'] for x in domains['james_bond']},'Eyes must stay original'
for id in ['dummy_robot','t-800']:assert not any(e['group']=='skin' for e in domains[id])
print('PASS: 1000 HSL/colorization cases match colorsys;',len(domains),'authored material domains, shared-atlas isolation and protected eyes.')
lua.execute('''
function deepcopy(v) if type(v)~='table' then return v end local out={} for k,x in pairs(v) do out[k]=deepcopy(x) end return out end
local doc={schema=1,character='default',metadata='keep',colors={other={clothing={hue=30,strength=.5,lightness=0,mode='hue'}}}}
local originalPixels={{220,40,60,128},{30,80,200,0}}
local files={};local writes=0;local failSave=false;local bulkWrites=0;local bulk=false
local width,height,rgb=2,1,false
local entries={{material='hotw_cloth',group='clothing',source='/base.png',map='/base.png'},{material='hotw_skin',group='skin',source='/base.png',map='/base.png'}}
FS={fileExists=function(_,p) return p=='/settings/hotw/character.json' or files[p]~=nil end,directoryCreate=function() end,
 findFiles=function(_,root) local list={} for p in pairs(files) do if p:sub(1,#root)==root then list[#list+1]=p end end return list end,
 removeFile=function(_,p) files[p]=nil end}
function jsonReadFile(p) if p=='/settings/hotw/character.json' then return deepcopy(doc) end return {schema=1,characters={default=entries,other=entries}} end
function readFile(p) return files[p] or deepcopy(doc) end
function writeFile(_,value) doc=deepcopy(value) end
function jsonWriteFile(_,value) writes=writes+1;doc=failSave and {} or deepcopy(value);return not failSave end
function log() end
function loadJsonMaterialsFile() end
function hptimer() return {stop=function() return 4 end} end
function ColorI(r,g,b,a) return {r=r,g=g,b=b,a=a} end
local function u32(n) return string.char(n%256,math.floor(n/256)%256,0,0) end
function GBitmap()
 local pixels
 return {loadFile=function(_,p) assert(p=='/base.png','Recolored output was used as source');pixels=deepcopy(originalPixels);return true end,
 getWidth=function() return width end,getHeight=function() return height end,
 getBytesPerPixel=function() return rgb and 3 or 4 end,
 getColor=function(_,x,y,c) assert(not rgb,'RGB bulk read fell back to native calls');local p=pixels[x+1];c.r,c.g,c.b,c.a=unpack(p);return true end,
 setColor=function(_,x,y,c) assert(not bulk);pixels[x+1]={c.r,c.g,c.b,c.a};return true end,
 init=function(_,w,h,alpha) assert(w==width and h==height and alpha) end,
 fromBuffer=bulk and function(_,buffer)
  local bytes=tostring(buffer)
  assert(#bytes==width*height*4)
  pixels={}
  for i=1,#bytes,4 do pixels[#pixels+1]={bytes:byte(i,i+3)} end
  bulkWrites=bulkWrites+1
  return true
 end or nil,
 saveFile=function(_,p)
  if p:sub(-4)=='.bmp' then
   local image={'BM',u32(56+24),u32(0),u32(56),u32(40),u32(width),u32(height),string.char(1,0,24,0),string.rep(string.char(0),24)}
   for y=height-1,0,-1 do for x=1,width do image[#image+1]=string.char(unpack(pixels[y*width+x],1,3)) end end
   files[p]=table.concat(image)
  else files[p]=deepcopy(pixels) end
  return true
 end}
end
local maps={hotw_cloth='/base.png',hotw_skin='/base.png'}
scenetree={findObject=function(name) return {setField=function(_,field,index,value) assert(field=='diffuseMap' and index==0);maps[name]=value end,reload=function() end} end}
local selected={id='default',materials='/mats.json'}
package.loaded['hotw/characters']={current=function() return selected end}
local colors=require('hotw/characterColors');colors.attach(selected)
local function finish() for i=1,100 do colors.step();if not colors.busy() then return end end error('Color job did not finish') end
assert(not colors.apply('invalid',{}).success and writes==0)
assert(colors.apply('clothing',{hue=120,strength=1,lightness=0,mode='hue'}).success)
assert(not colors.apply('skin',{hue=30,strength=1,lightness=0,mode='hue'}).success,'Overlapping color jobs accepted')
finish();assert(not colors.state().error)
assert(maps.hotw_cloth~='/base.png' and maps.hotw_skin=='/base.png','Shared atlas recolored both material groups')
assert(files[maps.hotw_cloth][1][4]==128 and files[maps.hotw_cloth][2][4]==0,'Alpha was changed')
assert(doc.metadata=='keep' and doc.colors.other.clothing.hue==30 and doc.character=='default')
local oldPath=maps.hotw_cloth
failSave=true;colors.apply('clothing',{hue=240,strength=.8,lightness=0,mode='colorize'});finish();failSave=false
assert(colors.state().error and maps.hotw_cloth==oldPath and files[oldPath],'Save failure lost working texture')
assert(doc.metadata=='keep' and doc.colors.default.clothing.hue==120,'Save failure erased settings')
colors.apply('clothing',{hue=240,strength=.8,lightness=0,mode='colorize'});finish()
local count=0;for _ in pairs(files) do count=count+1 end;assert(count==1,'Old slots accumulated')
bulk=true
colors.apply('skin',{hue=30,strength=.5,lightness=0,mode='hue'});finish()
local skinPath=maps.hotw_skin
assert(bulkWrites==1 and files[skinPath][1][4]==128 and files[skinPath][2][4]==0,'Bulk upload changed alpha')
bulk=false
colors.apply('clothing',require('hotw/colorMath').original());finish()
assert(maps.hotw_cloth=='/base.png' and maps.hotw_skin==skinPath,'Reset changed the other group')
local before=writes;for i=1,12000 do colors.step() end;assert(writes==before,'Idle renderer regenerated colors')
colors.detach();assert(next(files)==nil and maps.hotw_skin=='/base.png','Color cleanup retained generated files or modified materials')
colors.attach(selected);finish();assert(colors.state().values.skin.strength==.5 and maps.hotw_skin~='/base.png','Saved colors did not reload')
colors.detach()
assert(colors.apply('clothing',{hue=30,strength=.4,lightness=0,mode='hue'}).success,'First Apply could not initialize saved colors')
finish();assert(not colors.state().error and maps.hotw_cloth~='/base.png' and maps.hotw_skin~='/base.png','First Apply lost the other saved group')
colors.detach()
width,height,bulk,rgb=4,2,true,true
originalPixels={{255,80,0},{0,50,240},{10,10,10},{30,20,10},{70,80,90},{200,130,30},{0,20,60},{4,8,16}}
local tint={hue=240,strength=.7,lightness=.12,mode='colorize'}
assert(colors.apply('clothing',tint).success)
finish();assert(not colors.state().error)
for i,p in ipairs(files[maps.hotw_cloth]) do
 local r,g,b=require('hotw/colorMath').pixel(originalPixels[i][1],originalPixels[i][2],originalPixels[i][3],tint)
 assert(p[1]==r and p[2]==g and p[3]==b and p[4]==255,'RGB row order or channel order changed')
end
for file in pairs(files) do assert(file:sub(-4)~='.bmp','A temporary bitmap was left on disk') end
colors.detach()
width,height,bulk,rgb=2,1,false,false
originalPixels={{220,40,60,128},{30,80,200,0}}
''')
print('PASS: asynchronous jobs, alpha, per-material isolation, settings merge/rollback, bounded slots, independent reset, reload and no idle writes.')
lua.execute('''
local old=require('hotw/characterColors');old.detach()
local read=jsonReadFile
function jsonReadFile(p)
 if p=='/hotw/characterColors.json'then return {schema=1,characters={default={{material='hotw_pbr',group='clothing',source='/base.png',map='/base.png',field='baseColorMap'}}}}end
 return read(p)
end
local fields={}
scenetree.findObject=function(name)return {setField=function(_,field,_,value)assert(name=='hotw_pbr'and field=='baseColorMap');fields[field]=value end,reload=function()end}end
package.loaded['hotw/characterColors']=nil
local c=require('hotw/characterColors')
assert(c.apply('clothing',{hue=90,strength=.5,lightness=0,mode='colorize'}).success)
for i=1,20 do c.step()end
assert(not c.busy()and not c.state().error and fields.baseColorMap:find('/temp/hotw/appearance/',1,true))
c.detach();assert(fields.baseColorMap=='/base.png','PBR detach did not restore albedo')
''')
print('PASS: PBR color edits and restoration use baseColorMap, retaining legacy diffuseMap support')
