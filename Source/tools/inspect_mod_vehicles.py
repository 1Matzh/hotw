# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Read installed mod configuration and lever definitions without modifying archives."""
from pathlib import Path
from zipfile import ZipFile
import json,re
import numpy as np
from read_cdae import read as read_cached
root=Path(__file__).resolve().parents[1]
mods=Path('G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current/mods/vehicles')
result={}
for filename in ('BMW_G20_DOMESTIC_V1.4.zip','ftypekenemation.zip','mercedesgtkenemation.zip','aclasskenemation.zip'):
    with ZipFile(mods/filename)as z:
        configs=[n for n in z.namelist()if n.endswith('.pc')and n.startswith('vehicles/')]
        evidence={}
        for n in z.namelist():
            if not n.endswith('.jbeam'):continue
            text=z.read(n).decode('utf-8-sig',errors='replace')
            lines=text.splitlines()
            hits=[]
            for i,line in enumerate(lines):
                if re.search(r'shifter|gearlever|gear_lever|gearselector|gear_selector|"cameraRefNodes"',line,re.I):
                    hits.append({'line':i+1,'text':'\n'.join(lines[max(0,i-1):i+3])})
            if hits:evidence[n]=hits
        result[filename]={'configs':configs,'evidence':evidence}
folder=root/'experiments/stutter-2026-11';folder.mkdir(parents=True,exist_ok=True)
(folder/'mod-vehicles.json').write_text(json.dumps(result,indent=2))
for name,v in result.items():
    print(name,':',len(v['configs']),'configs')
    print('\n'.join(v['configs'][:6]))
    for path,hits in v['evidence'].items():
        if 'shifter'in path.lower()or name=='ftypekenemation.zip':
            print(path,json.dumps(hits[:15],ensure_ascii=False))
with ZipFile(mods/'ftypekenemation.zip')as z:
    raw=z.read('vehicles/jagftype15kene/jagftype15kene.cdae')
    if raw[0]!=31:
        matches=sorted({v.decode('ascii')for v in re.findall(rb'[A-Za-z0-9_:\-]*(?:shifter|shiftknob|gear|console)[A-Za-z0-9_:\-]*',raw,re.I)if len(v)<100})
        print('Legacy Jaguar mesh names:',matches)
        raise SystemExit(0)
    _,doc=read_cached(raw)
    array=doc['vectors']['objects']
    objects=np.frombuffer(array['data'],dtype='<i4').reshape(array['count'],array['size']//4)
    names=[]
    for obj in objects:
        name=doc['names'][obj[0]]
        if not re.search('shift|gear|interior|console',name,re.I):continue
        mesh=doc['meshes'][obj[2]]
        if mesh.get('verts'):
            points=np.frombuffer(mesh['verts']['data'],dtype='<f4').reshape(-1,3)
            info={'name':name,'min':points.min(0).tolist(),'max':points.max(0).tolist(),'node':int(obj[3])}
            names.append(info)
    (folder/'jaguar-meshes.json').write_text(json.dumps(names,indent=2))
    print('Jaguar mesh candidates:',json.dumps(names))
