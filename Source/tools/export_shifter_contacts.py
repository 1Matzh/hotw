"""Read official knob centres offline; never import vehicle meshes while driving."""
from pathlib import Path
from zipfile import ZipFile
import json
import xml.etree.ElementTree as E
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
q=lambda name:'{http://www.collada.org/2005/11/COLLADASchema}'+name
source='vehicles/common/racinginterior/generic_racing_interior.dae'
with ZipFile('G:/SteamLibrary/steamapps/common/BeamNG.drive/content/vehicles/common.zip') as z:
    root=E.fromstring(z.read(source))
props={}
for geo in root.findall('.//'+q('geometry')):
    name=geo.get('name','')
    if not name.startswith('grp_shifter_knob_'):continue
    mesh=geo.find(q('mesh'));ref=mesh.find(q('vertices')+'/'+q('input')).get('source')[1:]
    values=mesh.find(q('source')+'[@id="'+ref+'"]/'+q('float_array')).text
    positions=np.array(list(map(float,values.split()))).reshape(-1,3)
    props[name]=((positions.min(axis=0)+positions.max(axis=0))*.5).round(7).tolist()
(ROOT/'mod/hotw/shifterContacts.json').write_text(json.dumps({'schema':1,'source':source,'props':props},indent=2)+'\n',encoding='utf-8')
print(props)
