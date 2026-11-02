# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys, json
root=Path(__file__).resolve().parents[2]
with ZipFile(root/'Dist/handsonthewheel-wheel-test.zip','w',ZIP_DEFLATED) as archive:
    for path in (root/'Source/mod').rglob('*'):
        if not path.is_file(): continue
        name=path.relative_to(root/'Source/mod').as_posix()
        data=path.read_bytes()
        if name=='lua/ge/extensions/hotw.lua':
            data=data.decode().replace('return M',"local test=require('hotw/gameWheelValidation'); local update=M.onUpdate; M.onUpdate=function(dt) update(dt); test.update(dt) end; return M").encode()
        archive.writestr(name,data)
    archive.writestr('lua/common/hotw/gameWheelValidation.lua',(root/'Source/tests/game_wheel_validation.lua').read_bytes())
    if '--focus' in sys.argv:
        catalog=json.loads((root/'Source/mod/hotw/wheelCatalog.json').read_text(encoding='utf-8'))
        cases=[{'car':m['id'],'config':f'vehicles/{m["id"]}/{m["config"]}.pc'} for m in catalog['vehicles'] if m['id'] in ('citybus','etk800','pickup','covet')]
        archive.writestr('hotw/wheelValidationCases.json',json.dumps(cases))
    elif '--remaining' in sys.argv:
        catalog=json.loads((root/'Source/mod/hotw/wheelCatalog.json').read_text(encoding='utf-8'))
        previous=json.loads((root/'Source/references/wheel-validation/part1.json').read_text())
        completed={c['vehicle'] for c in previous['cases']}
        supported={m for w in catalog['wheels'] for m in w['vehicles']}
        cases=[{'car':m['id'],'config':f'vehicles/{m["id"]}/{m["config"]}.pc'} for m in catalog['vehicles'] if m['id'] in supported and m['id'] not in completed and m['id']!='simple_traffic' and m.get('config')]
        etk=next(m for m in catalog['vehicles'] if m['id']=='etk800')
        cases.append({'car':'etk800','config':f'vehicles/etk800/{etk["config"]}.pc','slot':'etk800_steer','part':'etk800_steer_paddles'})
        archive.writestr('hotw/wheelValidationCases.json',json.dumps(cases))
print('Built isolated wheel validation package.')
