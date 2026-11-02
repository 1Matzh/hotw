# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Approved SBR pose, canonical transfer, pad-size scaling, personal priority."""
from pathlib import Path
import json,sys,numpy as np
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'tools'),str(root/'tools/vendor')]
from export_foot_defaults import basis,rotation
from export_pedal_calibrations import export as export_calibrations
import tempfile
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x) for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x) for x in v])
    return v
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text())) if (root/'mod'/p.lstrip('/')).exists() else None
lua.execute("FS={fileExists=function() return false end};package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
targets=lua.eval("require('hotw/pedalTargets')")
contacts=json.loads((root/'mod/hotw/pedalContacts.json').read_text())['pedals']
reference=json.loads((root/'assets/foot_reference/sbr-pedals.json').read_text())
defaults=json.loads((root/'mod/hotw/feetDefaults.json').read_text())['poses']
bundled=json.loads((root/'mod/hotw/feetDefaults.json').read_text())
settings=lua.eval("require('hotw/pedalSettings')")
for key,expected in bundled.get('calibrations',{}).items():
    actual=settings.calibration(key)
    for field in ('position','rotation'):
        np.testing.assert_allclose(list(actual[field].values()),expected[field],atol=1e-7)
    for field in ('position','normal','forward'):
        np.testing.assert_allclose(list(actual.contact[field].values()),expected['contact'][field],atol=1e-12)
with tempfile.TemporaryDirectory() as directory:
    source,output=Path(directory)/'pedals.json',Path(directory)/'defaults.json'
    source.write_text(json.dumps({'poses':bundled['calibrations']}));original=source.read_bytes()
    output.write_text(json.dumps(bundled))
    assert export_calibrations(source,output)==len(bundled['calibrations'])
    assert json.loads(output.read_text())==bundled and source.read_bytes()==original
    before=output.read_bytes();invalid=json.loads(source.read_text());key=next(iter(invalid['poses']))
    invalid['poses'][key]['contact']['normal']=[0,0,0];source.write_text(json.dumps(invalid))
    try:export_calibrations(source,output)
    except ValueError:pass
    else:raise AssertionError('Invalid contact was accepted')
    assert output.read_bytes()==before,'Failed import changed the release defaults'
print(f"PASS: {len(bundled['calibrations'])} included calibrations load exactly; author import preserves shared poses and source settings, rejects bad contacts.")
def vector(v):return np.array([v[i] for i in range(1,4)])
for signal,entry in reference['poses'].items():
    _,mesh,_=entry['key'].split('::');contact=contacts[mesh];value=entry['value']
    pad,applied=targets.defaultContact(table(contact),signal);assert applied
    expected=np.array(value['contact']['position'])+basis(value['contact'])@np.array(value['position'])
    angles=basis(value['contact'])@rotation(value['rotation'])
    np.testing.assert_allclose(vector(pad.position),expected,atol=1e-7)
    np.testing.assert_allclose(vector(pad.forward),angles[:,1],atol=1e-7)
    np.testing.assert_allclose(vector(pad.normal),angles[:,2],atol=1e-7)
rng=np.random.default_rng(39)
for signal in defaults:
    base=defaults[signal];r=np.array(base['rotation']).reshape(3,3)
    for _ in range(40):
        up=rng.normal(size=3);up/=np.linalg.norm(up)
        f=rng.normal(size=3);f-=up*(f@up);f/=np.linalg.norm(f)
        x=np.cross(f,up);frame=np.column_stack((x,f,up))
        origin=rng.uniform(-.4,.4,3);width=rng.uniform(.03,.15);length=rng.uniform(.04,.3)
        raw={'position':origin.tolist(),'normal':up.tolist(),'forward':f.tolist(),'width':width,'length':length}
        actual,_=targets.defaultContact(table(raw),signal)
        offset=np.array(base['position'])*[width/base['width'],length/base['length'],1]
        np.testing.assert_allclose(vector(actual.position),origin+frame@offset,atol=1e-7)
        np.testing.assert_allclose(vector(actual.forward),(frame@r)[:,1],atol=1e-7)
        np.testing.assert_allclose(vector(actual.normal),(frame@r)[:,2],atol=1e-7)
print('PASS: all three approved SBR poses reproduced exactly; 120 unrelated/reversed pad frames and surface sizes preserve canonical pose.')
lua.execute('''
local vector={};vector.__index=vector
function vec3(x,y,z) if type(x)=='table' then x,y,z=x[1],x[2],x[3] end;return setmetatable({x=x or 0,y=y or 0,z=z or 0},vector) end
function vector.__add(a,b) return vec3(a.x+b.x,a.y+b.y,a.z+b.z) end
function vector.__sub(a,b) return vec3(a.x-b.x,a.y-b.y,a.z-b.z) end
function vector.__unm(a) return vec3(-a.x,-a.y,-a.z) end
function vector:squaredLength() return self.x^2+self.y^2+self.z^2 end
local q=setmetatable({}, {__mul=function(_,v) return v end})
function q:inversed() return self end
function quat() return q end
function quatFromDir() return q end
local geometry=require('hotw/pedalGeometry');geometry.revision=function() return 0 end
geometry.clear=function() end
geometry.request=function() error('Known SBR pads may not rescan meshes') end
local settings=require('hotw/pedalSettings');local saved
settings.calibration=function(key) if key=='sbr_brakepedal::brake' then return saved end end
local targets=require('hotw/pedalTargets');targets.clear()
local props={}
local meshes={'sbr_gaspedal','sbr_brakepedal','sbr_clutchpedal'}
local signals={'throttle','brake','clutch'}
local contacts=jsonReadFile('/hotw/pedalContacts.json').pedals
local data={vehicleDirectory='/vehicles/test/',props={}}
for id,name in ipairs(meshes) do
  data.props[id]={pid=id,mesh=name,func=signals[id]}
  local matrix={getColumn=function(_,axis) if axis==3 then return vec3(id*.1,-.5,.3) end;return vec3(axis==0 and 1 or 0,axis==1 and 1 or 0,axis==2 and 1 or 0) end,toQuatF=function() return {} end}
  props[id]={getLiveTransformWorld=function() return matrix end,getDataValue=function() return id==2 and 1 or 0 end}
end
local vehicle={getID=function() return 2 end,getPosition=function() return vec3() end,getProp=function(_,id) return props[id] end,getDirectionVector=function() return vec3(0,-1,0) end,getDirectionVectorUp=function() return vec3(0,0,1) end}
local function near(a,b) for i=1,3 do assert(math.abs(a[i]-b[i])<1e-7) end end
local result=targets.update(vehicle,data,vec3(),q,.25)
for id,name in ipairs(meshes) do
  local expected=targets.defaultContact(contacts[name],signals[id])
  expected.position[1]=expected.position[1]+id*.1;expected.position[2]=expected.position[2]-.5;expected.position[3]=expected.position[3]+.3
  for _,field in ipairs({'position','normal','forward'}) do near(result.pads[signals[id]][field],expected[field]) end
end
saved={position={.01,.02,.03},rotation={-3,7,9},contact=contacts.sbr_brakepedal}
local expected={position={unpack(saved.contact.position)},normal={unpack(saved.contact.normal)},forward={unpack(saved.contact.forward)}}
expected.position[1]=expected.position[1]+.2;expected.position[2]=expected.position[2]-.5;expected.position[3]=expected.position[3]+.3
expected=targets.adjust(expected,saved)
result=targets.update(vehicle,data,vec3(),q,.25)
for _,field in ipairs({'position','normal','forward'}) do near(result.pads.brake[field],expected[field]) end
assert(result.pads.brake.calibrated,'Personal pose must override bundled reference')
''')
print('PASS: runtime applies bundled defaults without player settings, reuses known surfaces, and preserves personal pose priority.')
