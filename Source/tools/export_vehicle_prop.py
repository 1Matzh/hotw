"""Convert validated neutral DAE to the stock D-Series steering-prop axes offline."""
import json
import xml.etree.ElementTree as E
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'mod/hotw'
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
E.register_namespace('',ns['c'])
tree=E.parse(root/'arms_neutral.dae')
scale=.19/json.loads((root/'model.json').read_text())['radius_m']
for name in ('positions','normals'):
    array=tree.find(f'.//c:source[@id="{name}"]/c:float_array',ns)
    values=list(map(float,array.text.split()))
    factor=scale if name=='positions' else 1
    array.text=' '.join(str(v*factor*(-1 if i%3<2 else 1)) for i,v in enumerate(values))
tree.find('.//c:geometry',ns).set('name','hotw_arms_prop')
node=tree.find('.//c:visual_scene/c:node',ns)
node.set('name','hotw_arms_prop'); node.set('id','hotw_arms_prop')
tree.write(root/'arms_vehicle.dae',encoding='utf-8',xml_declaration=True)
print('Exported vehicle-local prop, scale',scale)
