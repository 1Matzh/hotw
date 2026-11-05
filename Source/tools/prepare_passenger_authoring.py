# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Sample the passenger runtime reference for Blender authoring."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x)for x in v])
    return v
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
character=table(json.loads((root/'mod/hotw/characters.json').read_text())['characters'][0])
spec,locals_,pose=lua.eval("require('hotw/passengerPose')").prepare(character)
matrices=lambda values:[[values[i][n]for n in range(1,17)]for i in range(1,len(spec.nodes)+1)]
data={'schema':1,'bones':json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())['bones'],
      'pose':matrices(pose),'locals':matrices(locals_),'bind':matrices(spec.bind)}
out=root/'experiments/passengers';out.mkdir(exist_ok=True)
(out/'authoring-reference.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf-8')
print('Passenger authoring reference sampled from runtime.')
