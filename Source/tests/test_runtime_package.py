# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Validate the exact distribution graph, including editable-color sources."""
from pathlib import Path
from zipfile import ZipFile
import argparse,hashlib,json,re
root=Path(__file__).resolve().parents[1];mod=root/'mod'
layout=json.loads((root/'package-layout.json').read_text())
files={p.relative_to(mod).as_posix():p for p in mod.rglob('*')if p.is_file()}
version=json.loads((mod/'mod_info/handsonthewheel/info.json').read_text())['version']
parser=argparse.ArgumentParser()
parser.add_argument('--archive',type=Path,default=root.parent/'Dist'/('hotw-'+version+'.zip'))
parser.add_argument('--bundle-characters',action='store_true',default=None)
parser.add_argument('--local-metadata',action='store_true')
args=parser.parse_args()
with ZipFile(args.archive)as z:
    if args.bundle_characters is None:args.bundle_characters=len(json.loads(z.read('hotw/characters.json'))['characters'])>1
    names=set(z.namelist())
    assert f"local version = '{version}'" in z.read('lua/ge/extensions/hotw.lua').decode('utf-8')
    assert f'>v{version}</span>' in z.read('ui/ui-vue/mods/hotw/CalibrationMain.vue').decode('utf-8')
    expected=set(files)-set(layout['excluded'])
    if not args.local_metadata:
        expected={name for name in expected if not name.lower().startswith('mod_info/')}
        assert not any(name.lower().startswith('mod_info/') for name in names)
    if not args.bundle_characters:
        expected={name for name in expected if not name.startswith('hotw/characters/') and
                  (not name.startswith('ui/ui-vue/mods/hotw/assets/characters/') or name.endswith('/default.png'))}
    assert names==expected
    assert not any(n.endswith('.exe') for n in names)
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
    for name in ('index.html','hub.js','hub.css','web-library.js','game-files.js','languages.json','app_icon.png','InterVariable.woff2','LICENSE'):
        assert 'hotw/hub/'+name not in names
    assert not any(n.startswith('hotw/hub/')or n.endswith(('/hubBridge.lua','/hubValidation.lua','/hubAddon.lua'))for n in names)
    assert not any(n.endswith('.kn5')or '/testing/'in n for n in names)
print('PASS: compact ZIP matches source/overrides; all render DDS and CPU color PNGs present; no unused/source-only PNGs or test harness.')
