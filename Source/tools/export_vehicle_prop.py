# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Export an invisible cabin anchor; only the native actor renders the driver."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'mod/hotw'
# A tiny, valid triangle keeps a native transform without static arms.
anchor='''<?xml version="1.0" encoding="utf-8"?>
<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">
<asset><unit name="meter" meter="1"/><up_axis>Z_UP</up_axis></asset>
<library_effects><effect id="hotw_anchor-fx"><profile_COMMON><technique sid="common"><phong><diffuse><color>0 0 0 0</color></diffuse></phong></technique></profile_COMMON></effect></library_effects>
<library_materials><material id="hotw_anchor" name="hotw_anchor"><instance_effect url="#hotw_anchor-fx"/></material></library_materials>
<library_geometries><geometry id="anchor" name="hotw_arms_prop"><mesh>
<source id="positions"><float_array id="positions-array" count="9">0 0 0 0.00001 0 0 0 0.00001 0</float_array><technique_common><accessor source="#positions-array" count="3" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>
<source id="normals"><float_array id="normals-array" count="3">0 0 1</float_array><technique_common><accessor source="#normals-array" count="1" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>
<vertices id="vertices"><input semantic="POSITION" source="#positions"/></vertices>
<triangles count="1" material="hotw_anchor"><input semantic="VERTEX" source="#vertices" offset="0"/><input semantic="NORMAL" source="#normals" offset="1"/><p>0 0 1 0 2 0</p></triangles>
</mesh></geometry></library_geometries>
<library_visual_scenes><visual_scene id="Scene" name="Scene"><node id="hotw_arms_prop" name="hotw_arms_prop"><instance_geometry url="#anchor"><bind_material><technique_common><instance_material symbol="hotw_anchor" target="#hotw_anchor"/></technique_common></bind_material></instance_geometry></node></visual_scene></library_visual_scenes>
<scene><instance_visual_scene url="#Scene"/></scene>
</COLLADA>
'''
(root/'arms_vehicle.dae').write_text(anchor,encoding='utf-8')
print('Exported invisible vehicle prop anchor; no static driver geometry.')
