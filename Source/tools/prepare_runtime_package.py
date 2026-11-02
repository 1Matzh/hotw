# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Keep cooked render textures and only the PNGs needed for editable colors."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[1];MOD=ROOT/'mod'
def prepare():
    overrides={};needed=set()
    def cooked(ref):
        if not isinstance(ref,str)or not ref.startswith('/hotw/')or not ref.endswith('.png'):return ref
        target=ref[:-4]+'.dds'
        assert (MOD/target.lstrip('/')).is_file(),'Cook character texture before packaging: '+ref
        return target
    def keep(ref):
        if isinstance(ref,str)and ref.startswith('/hotw/'):needed.add(ref.lstrip('/'))
    for path in sorted(MOD.rglob('*materials.json')):
        raw=path.read_bytes();data=json.loads(raw)
        for material in data.values():
            for stage in material.get('Stages',[]):
                for field,value in list(stage.items()):
                    if field.endswith('Map')and isinstance(value,str):stage[field]=cooked(value);keep(stage[field])
        overrides[path.relative_to(MOD).as_posix()]={'sourceHash':hashlib.sha256(raw).hexdigest(),'content':data}
    path=MOD/'hotw/characterColors.json';raw=path.read_bytes();data=json.loads(raw)
    for entries in data['characters'].values():
        for entry in entries:
            entry['map']=cooked(entry['map']);keep(entry['map']);keep(entry['source'])
    overrides[path.relative_to(MOD).as_posix()]={'sourceHash':hashlib.sha256(raw).hexdigest(),'content':data}
    excluded=[]
    for path in (MOD/'hotw').rglob('*'):
        if path.suffix.lower()in {'.png','.dds'}and path.relative_to(MOD).as_posix()not in needed:
            excluded.append(path.relative_to(MOD).as_posix())
    payload={'schema':1,'overrides':overrides,'excluded':sorted(excluded)}
    (ROOT/'package-layout.json').write_text(json.dumps(payload,indent=2)+'\n',encoding='utf-8')
    size=sum((MOD/p).stat().st_size for p in excluded)
    print(f'Runtime package: omit {len(excluded)} unused/source texture files ({size/1048576:.1f} MiB); retain CPU color PNGs and cooked DDS.')
if __name__=='__main__':prepare()
