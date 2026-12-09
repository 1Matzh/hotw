# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Verify the standalone distribution has no optional download implementation."""
from pathlib import Path
from zipfile import ZipFile
import argparse,json,re
ROOT=Path(__file__).resolve().parents[2]
version=json.loads((ROOT/'Source/tools/hub/addon-version.json').read_bytes())['version']
base_version=json.loads((ROOT/'Source/mod/mod_info/handsonthewheel/info.json').read_bytes())['version']
parser=argparse.ArgumentParser()
parser.add_argument('--archive',type=Path,default=ROOT/f'Dist/hotw-hub-addon-{version}.zip')
args=parser.parse_args()
with ZipFile(ROOT/'Dist'/f'hotw-{base_version}.zip')as base,ZipFile(args.archive)as addon:
    core,optional=set(base.namelist()),set(addon.namelist())
    assert not core.intersection(optional),'Addon replaces standalone files'
    assert [c['id']for c in json.loads(base.read('hotw/characters.json'))['characters']]==['default']
    assert not any(p.startswith('hotw/characters/')for p in core)
    for path in core:
        if path.endswith(('.lua','.js','.vue','.html')):
            text=base.read(path).decode('utf-8')
            assert 'raw.githubusercontent.com'not in text,path
            assert 'github.com/1Matzh/hotw-hub'not in text and 'openHubAddonReleases'not in text,path
            assert "require('socket')"not in text and 'new XMLHttpRequest'not in text,path
    assert {'hotw/hub/addon.json','lua/common/hotw/hubBridge.lua','lua/common/hotw/hubValidation.lua','lua/common/hotw/hubAddon.lua'}<=optional
    info_dir='mod_info/hotwhub/'
    info=json.loads(addon.read(info_dir+'info.json'))
    assert info['tagid']==info_dir.split('/')[1].upper()
    assert info['version']==version
    assert info['icon']=='icon.jpg'
    assert addon.read(info_dir+info['icon'])==(ROOT/'Source/addons/hotw-hub/mod'/info_dir/info['icon']).read_bytes()
    html=addon.read('hotw/hub/index.html').decode()
    assert re.search(r'id="support"[^>]+buymeacoffee',html)
    assert 'data-icon="heart"'in html
    assert not any(p.endswith(('.xml','.dae','.dds'))for p in optional),'Addon should not bundle character models'
print('PASS: independent one-driver ZIP; separate non-overriding Hub addon; download code absent from base; heart support icon.')
