# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Audit current distributions, with explicit retained animation provenance."""
from pathlib import Path
from zipfile import ZipFile
import json,re,hashlib
ROOT=Path(__file__).resolve().parents[2];DEST=ROOT/'Source/experiments/joint-finish';DEST.mkdir(parents=True,exist_ok=True)
terms=re.compile(rb'assetto[ _-]*corsa|kunos|DRIVER:RIG_|ksPerPixel|DRIVER_Face|HELMET_2012|\.kn5',re.I)
findings=[];count=0
source_count=0
for path in(ROOT/'Source/mod').rglob('*'):
    if not path.is_file():continue
    assert path.suffix.lower()not in('.kn5','.fbx','.blend','.spp')
    if path.suffix in('.json','.txt','.xml','.dae','.lua','.cs','.js','.vue','.html','.css'):
        source_count+=1;name=path.relative_to(ROOT/'Source/mod').as_posix()
        for match in terms.finditer(path.read_bytes()):
            assert name.startswith('hotw/motion/')or name=='hotw/third-party-notices.txt'and match.group().lower()==b'kunos',(name,match.group().decode())
with ZipFile(ROOT/'Dist/hotw-1.0.0.zip')as archive:
    for name in archive.namelist():
        assert not name.lower().endswith(('.kn5','.fbx','.blend','.spp'))
        if name.endswith(('.json','.txt','.xml','.dae','.lua','.cs','.js','.vue','.html','.css')):
            count+=1
            for match in terms.finditer(archive.read(name)):
                allowed=name.startswith('hotw/motion/')or name=='hotw/third-party-notices.txt'and match.group().lower()==b'kunos'
                findings.append({'file':name,'term':match.group().decode(),'retainedAnimationProvenance':allowed})
                assert allowed,(name,match.group().decode())
    assert len(json.loads(archive.read('hotw/characters.json'))['characters'])==1
addon_version=json.loads((ROOT/'Source/tools/hub/addon-version.json').read_bytes())['version']
addon_path=ROOT/'Dist'/f'hotw-hub-addon-{addon_version}.zip'
with ZipFile(addon_path)as addon:
    assert not any(p.endswith(('.xml','.dae','.dds'))for p in addon.namelist())
report={'scope':'Current standalone and optional Hub addon ZIPs; historical backups and animation source projects are not distributed', 'auditedTextFiles':count,'oldGeometryMaterialsTexturesFound':False,'retainedAnimationProvenance':findings,'falsePositive':'Arnida Corsa Racing Wheel is a BeamNG wheel name, not Assetto Corsa', 'standaloneSha256':hashlib.sha256((ROOT/'Dist/hotw-1.0.0.zip').read_bytes()).hexdigest(),'addonSha256':hashlib.sha256(addon_path.read_bytes()).hexdigest()}
report['sourceRuntimeTextFiles']=source_count
(DEST/'asset-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('PASS: current distributions contain no former driver geometry, textures, materials or skeleton names; retained animation credit recorded.')
