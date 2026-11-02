# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Include approved body poses by vehicle model, independently of wheels."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/vendor'))
from lupa.luajit21 import LuaRuntime


def export(settings,output):
    source=json.loads(settings.read_text(encoding='utf-8-sig'))
    if source.get('schema')!=1 or not isinstance(source.get('vehicles'),dict):
        raise ValueError('Expected settings/hotw/body.json with vehicle poses.')
    existing=json.loads(output.read_text(encoding='utf-8')) if output.exists() else {'schema':1,'vehicles':{}}
    lua=LuaRuntime(unpack_returned_tuples=True)
    lua.execute("package.path=.....'/?.lua;'..package.path",str(ROOT/'mod/lua/common').replace('\\','/'))
    validator=lua.eval("require('hotw/wheelSettings')").validate
    def table(v):
        if isinstance(v,dict):return lua.table_from({k:table(x) for k,x in v.items()})
        if isinstance(v,list):return lua.table_from([table(x) for x in v])
        return v
    values={**existing.get('vehicles',{}),**source['vehicles']};clean={}
    for key,value in sorted(values.items()):
        if not key.startswith('/vehicles/') or not key.endswith('/'):
            raise ValueError('Invalid vehicle key: '+key)
        hand={'position':[0,0,0],'rotation':[0,0,0]}
        body=validator(table({'L':hand,'R':hand,'arms':value})).arms
        clean[key]={field:[body[field][i] for i in range(1,4)] for field in ('position','rotation')}
        clean[key].update(natural=body.natural,bend=body.bend,elbowWidth=body.elbowWidth)
    output.write_text(json.dumps({'schema':1,'vehicles':clean},indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return len(clean)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--settings',required=True,type=Path)
    args=parser.parse_args()
    print(f"Exported {export(args.settings,ROOT/'mod/hotw/bodyDefaults.json')} vehicle body poses.")
