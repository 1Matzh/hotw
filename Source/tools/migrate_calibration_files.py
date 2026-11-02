# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Run the mod's verified migration on a closed game's HOTW settings folder."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/vendor'))
from lupa.luajit21 import LuaRuntime


def migrate(settings,apply=False):
    settings=settings.resolve(strict=True)
    virtual={}
    originals={}
    prefix='/settings/hotw/'

    def physical(path):
        if not path.startswith(prefix):
            raise ValueError('Unexpected migration output: '+path)
        target=(settings/path[len(prefix):]).resolve()
        if not target.is_relative_to(settings):
            raise ValueError('Migration path escaped HOTW settings.')
        return target

    def raw(path):
        if path in virtual:return virtual[path]
        if path.startswith(prefix):
            target=physical(path)
            value=target.read_bytes() if target.is_file() else None
            originals.setdefault(path,value)
            return value
        if path=='/hotw/wheelCatalog.json':return (ROOT/'mod/hotw/wheelCatalog.json').read_bytes()
        return None

    lua=LuaRuntime(unpack_returned_tuples=True)
    lua.execute("package.path=.....'/?.lua;'..package.path",str(ROOT/'mod/lua/common').replace('\\','/'))

    def table(value):
        if isinstance(value,dict):return lua.table_from({k:table(v) for k,v in value.items()})
        if isinstance(value,list):return lua.table_from([table(v) for v in value])
        return value

    def plain(value):
        if lua.eval('type')(value)!='table':return value
        keys=list(value.keys())
        if keys and set(keys)==set(range(1,len(keys)+1)):return [plain(value[i]) for i in range(1,len(keys)+1)]
        return {key:plain(value[key]) for key in keys}

    def read_json(path):
        value=raw(path)
        return table(json.loads(value.decode('utf-8-sig'))) if value is not None else None

    def write_json(path,value,*_):
        physical(path);virtual[path]=(json.dumps(plain(value),indent=2,allow_nan=False)+'\n').encode();return True

    def remove(_,path):
        physical(path);virtual[path]=None;return True

    lua.globals().jsonReadFile=read_json
    lua.globals().jsonWriteFile=write_json
    lua.globals().FS=lua.table_from({'directoryCreate':lambda *_:True,'removeFile':remove})
    lua.execute("function deepcopy(v) if type(v)~='table' then return v end local t={} for k,x in pairs(v) do t[k]=deepcopy(x) end return t end")
    store=lua.eval("require('hotw/calibrationFiles')")
    documents={kind:plain(store.get(kind)) for kind in ('hands','body','feet')}
    for legacy in ('wheels.json','pedals.json'):
        if raw(prefix+legacy) is not None:
            raise ValueError('Migration did not finish; sources were retained.')
    changes={path:value for path,value in virtual.items() if value!=raw_original(path,settings,originals)}
    if apply:
        def replace(target,value):
            target.parent.mkdir(parents=True,exist_ok=True)
            if value is None:
                target.unlink(missing_ok=True)
                return
            with tempfile.NamedTemporaryFile(dir=target.parent,prefix='.hotw-migrate-',delete=False) as handle:
                temporary=Path(handle.name);handle.write(value)
            try:os.replace(temporary,target)
            finally:temporary.unlink(missing_ok=True)
        try:
            # All replacements/backups must exist before archiving old names.
            for path,value in changes.items():
                if value is not None:replace(physical(path),value)
            for path,value in changes.items():
                if value is not None:assert physical(path).read_bytes()==value
            for path,value in changes.items():
                if value is None:replace(physical(path),None)
        except Exception:
            for path in reversed(changes):replace(physical(path),raw_original(path,settings,originals))
            raise
    return {'applied':apply,'changedFiles':list(changes),'hands':len(documents['hands'].get('wheels',{})),
            'body':list(documents['body'].get('vehicles',{})),'feet':len(documents['feet'].get('poses',{}))}


def raw_original(path,settings,originals):
    if path not in originals:
        target=settings/path.removeprefix('/settings/hotw/')
        originals[path]=target.read_bytes() if target.is_file() else None
    return originals[path]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--settings',type=Path,required=True)
    parser.add_argument('--apply',action='store_true',help='Commit the reviewed migration; otherwise only simulate it.')
    args=parser.parse_args()
    print(json.dumps(migrate(args.settings,args.apply),indent=2))
