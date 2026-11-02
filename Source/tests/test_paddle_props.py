# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Paddle mesh partitioning and reversible, side-specific native travel."""
from pathlib import Path
from zipfile import ZipFile
import json,sys,xml.etree.ElementTree as E
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(value):
    if isinstance(value,dict):return lua.table_from({k:table(v)for k,v in value.items()})
    if isinstance(value,list):return lua.table_from([table(v)for v in value])
    return value
catalog=json.loads((root/'mod/hotw/paddleCatalog.json').read_text())
sources={};written={};reads={}
def read(path):
    reads[path]=reads.get(path,0)+1
    if path not in sources:
        car=path.split('/')[2]
        with ZipFile(Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/content/vehicles')/(car+'.zip'))as z:
            sources[path]=z.read(path.lstrip('/')).decode('utf-8-sig')
    return sources[path]
lua.globals().readFile=read
wheel_catalog=json.loads((root/'mod/hotw/wheelCatalog.json').read_text())
lua.globals().jsonReadFile=lambda path:table(catalog if path=='/hotw/paddleCatalog.json'else wheel_catalog if path=='/hotw/wheelCatalog.json'else{})
lua.globals().writeFile=lambda path,text:written.__setitem__(path,text)or True
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute("function deepcopy(v)if type(v)~='table'then return v end;local r={}for k,x in pairs(v)do r[k]=deepcopy(x)end;return r end;FS={directoryCreate=function()end}")
meshes=lua.eval("require('hotw/paddleMeshes')")
Q=lambda n:'{http://www.collada.org/2005/11/COLLADASchema}'+n
for name,definition in catalog['meshes'].items():
    data=table({'props':{0:{'mesh':name,'func':'steering','rotation':{'y':1},'translation':{'x':0,'y':0,'z':0},'idRef':1,'idX':2,'idY':3}}})
    assert meshes.prepare(data),name
    assert len(written)>0
    path=meshes.directory()+'hotw_paddle_'+name+'.dae'
    doc=E.fromstring(written[path]);nodes=doc.findall('.//'+Q('visual_scene')+'/'+Q('node'))
    effects={e.get('id')for e in doc.findall('.//'+Q('effect'))}
    for material in doc.findall('.//'+Q('material')):
        assert material.find(Q('instance_effect')).get('url')[1:]in effects,'Native COLLADA import needs a valid effect'
    assert len(nodes)==(3 if definition['wheel']else 2)
    totals=[]
    for geo in doc.findall('.//'+Q('geometry')):
        assert geo.get('name').startswith('hotw_paddle_'), 'Native mesh identity must be unique'
        total=0
        for prim in geo.findall(Q('mesh')+'/'+Q('triangles')):
            stride=max(int(i.get('offset','0'))for i in prim.findall(Q('input')))+1
            numbers=prim.find(Q('p')).text.split()
            assert len(numbers)==int(prim.get('count'))*stride*3
            total+=int(prim.get('count'))
        assert total>0;totals.append(total)
    assert sum(totals)==sum(p['count']for p in definition['primitives']), 'Wheel/paddle partition lost or duplicated triangles'
    assert {p.hotwPaddleSide for p in data.props.values()if p.hotwPaddleSide}=={'R','L'}
    assert all(p.mesh.startswith('hotw_paddle_')for p in data.props.values()), 'Native requestMesh must request the split mesh'
    if definition['wheel']:
        wheel=lua.eval("require('hotw/wheelSelector')").select(data.props,False)
        assert wheel and wheel.hotwPaddleSource==name,('Split wheel lost its calibration identity',name,[(p.mesh,p.hotwPaddleSide,p.hotwPaddleSource)for p in data.props.values()])
    before=dict(written);assert not meshes.prepare(data);assert written==before
    second=table({'props':{0:{'mesh':name,'func':'steering'}}});assert meshes.prepare(second)
    assert written==before, 'Returning to a cached wheel rebuilt its meshes'
assert len(written)==9

lua.execute('''
local vector={};vector.__index=vector
function vec3(x,y,z)if type(x)=='table'then x,y,z=x.x or x[1],x.y or x[2],x.z or x[3]end;return setmetatable({x=x or 0,y=y or 0,z=z or 0},vector)end
function vector.__add(a,b)return vec3(a.x+b.x,a.y+b.y,a.z+b.z)end
function vector.__sub(a,b)return vec3(a.x-b.x,a.y-b.y,a.z-b.z)end
function vector.__unm(a)return vec3(-a.x,-a.y,-a.z)end
function vector.__mul(a,b)return vec3(a.x*b,a.y*b,a.z*b)end
function vector:squaredLength()return self.x^2+self.y^2+self.z^2 end
function vector:normalized()return self*(1/math.sqrt(self:squaredLength()))end
function vector:dot(b)return self.x*b.x+self.y*b.y+self.z*b.z end
local identity=setmetatable({},{__mul=function(_,v)return v end});function identity:inversed()return self end
function quat()return identity end;function quatFromDir()return identity end
local props={}
local function native(x)
 local p={base=vec3(x,.2,.3),writes=0}
 function p:getBaseTranslationGlobal()return self.base end
 function p:setBaseTranslationGlobal(v)self.base=vec3(v);self.writes=self.writes+1 end
 p.setBaseTranslationGlobalRigid=p.setBaseTranslationGlobal;p.setBaseTranslationGlobalElastic=p.setBaseTranslationGlobal
 return p
end
props[1]=native(.1);props[2]=native(-.1)
local vehicle={getProp=function(_,id)return props[id]end,getDirectionVector=function()return vec3(0,-1,0)end,getDirectionVectorUp=function()return vec3(0,0,1)end}
local data={props={{pid=1,hotwPaddleSide='L',func='steering'},{pid=2,hotwPaddleSide='R',func='steering'}}}
local paddles=require('hotw/paddleProps')
assert(paddles.side({mesh='grouped_paddles',func='steering'})==nil)
assert(paddles.side({mesh='mod_paddle_right',func='steering'})=='R')
assert(paddles.side({mesh='mod_paddle_left',func='shiftDown'})==nil,'Do not double-animate native independent paddles')
local state={L={},R={clip='up',time=.12,duration=.24}}
paddles.update(vehicle,data,state)
assert(math.abs(props[2].base.y-.206)<1e-9 and props[1].writes==0,'Right paddle pivot must move 6mm opposite the visible forward travel, without moving left')
local writes=props[2].writes
paddles.update(vehicle,data,state);assert(math.abs(props[2].base.y-.206)<1e-9,'Offsets accumulated across frames')
state.R.time=.24;paddles.update(vehicle,data,state);assert(math.abs(props[2].base.y-.2)<1e-9,'Paddle did not return')
state.L={clip='down',time=.12,duration=.24};state.R.time=.12
paddles.update(vehicle,data,state);assert(props[1].base.y>.2 and props[2].base.y>.2,'Concurrent paddles')
paddles.restore();assert(props[1].base.y==.2 and props[2].base.y==.2,'Disable/hide restoration')
paddles.update(vehicle,data,state);props[2].base=vec3(-.1,.5,.3)
paddles.reset();assert(props[2].base.y==.5 and props[1].base.y==.2,'Overwrote another component modification')
props[2]=native(-.1);paddles.update(vehicle,data,state)
data.props[2].disabled=true;paddles.update(vehicle,data,state);assert(props[2].base.y==.2,'Disabled paddle not restored')
data.props[2].disabled=false;paddles.reset()
-- A paused replay repeats the same channel phase, not a new wall-clock pulse.
paddles.update(vehicle,data,state);local paused=props[2].base.y
for i=1,20 do paddles.update(vehicle,data,state);assert(props[2].base.y==paused)end
paddles.update(vehicle,{props={}},{});assert(props[2].base.y==.2,'Part/vehicle switch not restored')
''')
print('PASS: 9 stock mesh partitions conserve every face; cached builds, independent 6mm travel, release, pause, disable/reset and foreign-edit ownership.')
