# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Validate the exact distribution graph, including editable-color sources."""
from pathlib import Path
from zipfile import ZipFile
import argparse,hashlib,json,re,struct
root=Path(__file__).resolve().parents[1];mod=root/'mod'
layout=json.loads((root/'package-layout.json').read_text())
files={p.relative_to(mod).as_posix():p for p in mod.rglob('*')if p.is_file()}
version=json.loads((mod/'mod_info/handsonthewheel/info.json').read_text())['version']
parser=argparse.ArgumentParser()
parser.add_argument('--archive',type=Path,default=root.parent/'Dist'/('hotw-'+version+'.zip'))
parser.add_argument('--bundle-characters',action='store_true')
args=parser.parse_args()
with ZipFile(args.archive)as z:
    names=set(z.namelist())
    expected=set(files)-set(layout['excluded'])
    if not args.bundle_characters:
        expected={name for name in expected if not name.startswith('hotw/characters/') and
                  (not name.startswith('ui/ui-vue/mods/hotw/assets/characters/') or name.endswith('/default.png'))}
    helper='hotw/tools/HOTW-Hub.exe'
    helper_manifest='hotw/tools/hub.json'
    licenses={'hotw/tools/python-license.txt','hotw/tools/pyinstaller-license.txt'}
    assert names==expected | {helper,helper_manifest} | licenses
    assert all(z.getinfo(name).file_size>0 for name in licenses)
    executable=z.read(helper)
    assert json.loads(z.read(helper_manifest))=={'size':len(executable),'sha256':hashlib.sha256(executable).hexdigest()}
    pe_offset=struct.unpack_from('<I',executable,0x3c)[0]
    assert executable[:2]==b'MZ' and executable[pe_offset:pe_offset+4]==b'PE\0\0'
    assert struct.unpack_from('<H',executable,pe_offset+24+68)[0]==2  # Windows GUI subsystem
    for name in expected:
        if not args.bundle_characters and name=='hotw/characters.json':
            expected_default=next(c for c in json.loads(files[name].read_bytes())['characters'] if c['id']=='default')
            assert json.loads(z.read(name))=={'schema':1,'characters':[expected_default]}
            continue
        if name in layout['overrides']:
            entry=layout['overrides'][name]
            assert hashlib.sha256(files[name].read_bytes()).hexdigest()==entry['sourceHash']
            content=entry['content']
            if not args.bundle_characters and name=='hotw/characterColors.json':
                content={**content,'characters':{'default':content['characters']['default']}}
            assert json.loads(z.read(name))==content
        else:
            packaged,source=z.read(name),files[name].read_bytes()
            if name.endswith(('.lua','.vue','.js','.hlsl','.cs','.json','.txt','.xml','.dae')):
                # Published Windows archives can contain repeated CR before
                # LF. Preserve all text content while accepting line endings.
                packaged=re.sub(rb'\r+\n',b'\n',packaged)
                source=re.sub(rb'\r+\n',b'\n',source)
            assert packaged==source,name
    for name in names:
        if not name.endswith('materials.json'):continue
        for mat in json.loads(z.read(name)).values():
            for stage in mat.get('Stages',[]):
                for field,value in stage.items():
                    if field.endswith('Map')and value:
                        assert value.endswith('.dds'),value
                        assert value.lstrip('/')in names,value
    sources=set()
    for entries in json.loads(z.read('hotw/characterColors.json'))['characters'].values():
        for entry in entries:
            assert entry['map'].endswith('.dds')and entry['source'].endswith('.png')
            assert entry['map'].lstrip('/')in names and entry['source'].lstrip('/')in names
            sources.add(entry['source'].lstrip('/'))
    assert {n for n in names if n.startswith('hotw/')and n.endswith('.png')}==sources
    assert not any(n.endswith('.kn5')or '/testing/'in n for n in names)
print('PASS: compact ZIP matches source/overrides; all render DDS and CPU color PNGs present; no unused/source-only PNGs or test harness.')
