# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Build a separate, source-pinned native camera diagnostic; never install it."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / 'Source/mod'


def build(base,output,variant,characters=None):
    import re
    catalog=json.loads((MOD/'hotw/characters.json').read_text())
    ids=['senna','takumi']if variant=='before'else[c['id']for c in catalog['characters']]
    if characters:ids=characters
    overlay={}
    for c in catalog['characters']:
        for field in ('model','meshes','feet','materials','thumbnail'):
            path=c[field].lstrip('/');overlay[path]=(MOD/path).read_bytes()
        for path in (MOD/'hotw/characters'/c['id']).rglob('*'):
            if path.is_file():overlay[path.relative_to(MOD).as_posix()]=path.read_bytes()
        if variant=='before'and c['id']in ids:
            path=c['model'].lstrip('/');text=overlay[path].decode()
            for tag,name in [('geometry','hotw_character_cull_bounds'),('node','hotw_character_cull_bounds_node')]:
                text,count=re.subn('<'+tag+' id="'+name+'".*?</'+tag+'>','',text,flags=re.S);assert count==1
            overlay[path]=text.encode()
    overlay['hotw/characters.json']=json.dumps(catalog).encode()
    overlay['lua/ge/extensions/hotwDriverCullValidation.lua']=(ROOT/'Source/tests/game_driver_cull_validation.lua').read_bytes()
    expected={c['id']:hashlib.sha256(overlay[c['model'].lstrip('/')].decode().replace('\r\n','\n').encode()).hexdigest()for c in catalog['characters']if c['id']in ids}
    overlay['hotw/driver-cull-build.json']=json.dumps({'variant':variant,'characters':ids,'expectedModelHashes':expected,'overlaySha256':{name:hashlib.sha256(data).hexdigest()for name,data in overlay.items()}}).encode()
    with ZipFile(base)as source,ZipFile(output,'w',ZIP_DEFLATED)as target:
        for name in source.namelist():
            if name in overlay:continue
            data=source.read(name)
            if name=='scripts/hotw/modScript.lua':data+=b"\nextensions.load('hotwDriverCullValidation')\nsetExtensionUnloadMode('hotwDriverCullValidation','manual')\n"
            target.writestr(name,data)
        for name,data in overlay.items():target.writestr(name,data)
    print('Camera validation',variant,ids,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('variant',choices=['before','after']);p.add_argument('--characters',nargs='+');a=p.parse_args()
    build(ROOT/'Dist/hotw-1.0.0.zip',ROOT/('Dist/hotw-cull-'+a.variant+'.zip'),a.variant,a.characters)
