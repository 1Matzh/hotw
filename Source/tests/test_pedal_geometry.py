# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Measure custom mesh IDs and disguised CDAE from real installed mod shapes."""
from pathlib import Path
from zipfile import ZipFile
import sys,json,xml.etree.ElementTree as E,subprocess,struct
import numpy as np
import re
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'tools/vendor'),str(root/'tools')]
from export_wheel_catalog import decode_jbeam
from lupa.luajit21 import LuaRuntime
from export_pedal_contacts import cached_pads,measure_pad,Q,node_transform
lua=LuaRuntime(unpack_returned_tuples=True)
common='G:/SteamLibrary/steamapps/common/BeamNG.drive/lua/common'
lua.execute("package.path=.....'/?.lua;'..package.path",common)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
geometry=lua.eval("require('hotw/pedalGeometry')")
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x) for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x) for x in v])
    return v
def compare(raw,names,expected):
    actual=geometry.measure(raw,table({n:True for n in names}))
    for name in names:
        assert actual[name] is not None,name
        for key in ('position','normal','forward'):
            np.testing.assert_allclose([actual[name][key][i] for i in range(1,4)],expected[name][key],atol=1e-6,err_msg=name+' '+key)
folder=Path('G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current/mods/vehicles')
with ZipFile(folder/'toyotalandcruiser300kenemation.zip') as z:
    raw=z.read('vehicles/lc300ken/lc300ken.dae')
names=['lc300ken_brakepedal','lc300ken_gaspedal','lc300ken_brakepedal_RHD','lc300ken_gaspedal_RHD']
# Node's bundled Zstandard codec is a test-only oracle; the mod uses the engine.
header_size=struct.unpack_from('<I',raw,4)[0]
body=subprocess.check_output(['C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe','-e',"const z=require('node:zlib'),fs=require('node:fs');process.stdout.write(z.zstdDecompressSync(fs.readFileSync(0)));"],input=raw[8+header_size:])
from read_cdae import Reader
header=Reader(raw,8).read();header['compression']=False
# Binary output must not pass through Lupa's UTF-8 decoder.
binary_lua=LuaRuntime(unpack_returned_tuples=True,encoding=None)
binary_lua.execute(b"package.path=.....'/?.lua;'..package.path",common.encode())
def bt(v):
    if isinstance(v,dict):return binary_lua.table_from({k.encode():bt(x) for k,x in v.items()})
    if isinstance(v,list):return binary_lua.table_from([bt(x) for x in v])
    return v.encode() if isinstance(v,str) else v
packed_header=binary_lua.eval(b"require('libs/lua-MessagePack/MessagePack').pack")(bt(header))
raw=raw[:4]+struct.pack('<I',len(packed_header))+packed_header+body
expected=cached_pads(raw,set(names));compare(raw,names,expected)
print('PASS: Land Cruiser custom meshes, LHD/RHD, cached shape under .dae extension.')
with ZipFile(Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/content/vehicles/scintilla.zip')) as z:
    # Use the official geometry as an independent XML-format oracle.
    raw=next(z.read(n) for n in z.namelist() if n.endswith('.dae') and b'scintilla_pedals_throttle' in z.read(n))
doc=E.fromstring(raw);geos={g.get('id'):g for g in doc.findall('.//'+Q('geometry'))}
names=['scintilla_pedals_throttle','scintilla_pedals_brake'];expected={}
def visit(node,parent):
    transform=parent@node_transform(node);name=node.get('name');inst=node.find(Q('instance_geometry'))
    if name in names and inst is not None:expected[name]=measure_pad(geos[inst.get('url')[1:]],transform)
    for child in node.findall(Q('node')):visit(child,transform)
for scene in doc.findall('.//'+Q('visual_scene')):
    for node in scene.findall(Q('node')):visit(node,np.eye(4))
compare(raw,names,expected)
print('PASS: XML surfaces match the independently measured brake and accelerator.')

if '--inspect-mods' in sys.argv:
    for archive in ('camarokenemation.zip','silviakenemation.zip','ftypekenemation.zip'):
        with ZipFile(folder/archive) as z:
            wanted=set();rows=[]
            for filename in z.namelist():
                if not filename.endswith('.jbeam'):continue
                source=z.read(filename).decode('utf-8-sig',errors='replace')
                if not re.search(r'\[\s*"(?:throttle|brake|clutch)[^"]*"\s*,',source):continue
                try:parts=decode_jbeam(source)
                except Exception as e:print('JBEAM parse:',filename,str(e)[:80]);continue
                for part in parts.values():
                    if not isinstance(part,dict):continue
                    for row in part.get('props',[]):
                        if isinstance(row,list) and len(row)>1 and row[0] in ('throttle','brake','clutch','throttle_input','brake_input','clutch_input'):
                            wanted.add(row[1]);rows.append(row[:2])
            print(archive,sorted({tuple(row) for row in rows}))
            for filename in z.namelist():
                if not filename.endswith('.dae'):continue
                raw=z.read(filename)
                if not any(n.encode() in raw for n in wanted):continue
                if raw[:1]!=b'<':
                    version=struct.unpack_from('<I',raw,0)[0]&255
                    if version!=31:
                        print(filename,'legacy cached version',version);continue
                    hsize=struct.unpack_from('<I',raw,4)[0];header=Reader(raw,8).read()
                    body=raw[8+hsize:]
                    if header['compression']:
                        body=subprocess.check_output(['C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe','-e',"const z=require('node:zlib'),fs=require('node:fs');process.stdout.write(z.zstdDecompressSync(fs.readFileSync(0)));"],input=body)
                    header['compression']=False;packed_header=binary_lua.eval(b"require('libs/lua-MessagePack/MessagePack').pack")(bt(header))
                    raw=raw[:4]+struct.pack('<I',len(packed_header))+packed_header+body
                measured=geometry.measure(raw,table({n:True for n in wanted}))
                print(filename,{n:None if measured[n] is None else [round(measured[n].position[i],4) for i in range(1,4)] for n in wanted})
                if raw[:1]!=b'<':
                    from read_cdae import read as read_cached
                    _,shape=read_cached(raw)
                    objs=np.frombuffer(shape['vectors']['objects']['data'],dtype='<i4').reshape(-1,6)
                    for obj in objs:
                        name=shape['names'][obj[0]]
                        if 'pedal' in name.lower():print('object',name,'mesh types',[m['type'] for m in shape['meshes'][obj[2]:obj[2]+obj[1]]])
