# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Translation must survive the actual Blender export transform conversion."""
import ast,math
from pathlib import Path
from mathutils import Matrix,Vector,Euler
root=Path(__file__).resolve().parents[1]
tree=ast.parse((root/'tools/export_steering_hand_pose.py').read_text())
function=next(node for node in tree.body if isinstance(node,ast.FunctionDef)and node.name=='hand_transform')
scope={'math':math}
exec(compile(ast.Module(body=[function],type_ignores=[]),'<hand transform exporter>','exec'),scope)
for offset in ((.012,0,0),(0,-.02,.005),(-.008,.01,.03)):
    source=Euler((.3,-.2,.1)).to_matrix().to_4x4();source.translation=Vector(offset)
    result=scope['hand_transform'](source)
    assert (result.translation-source.translation).length<1e-8
    assert max(abs(result[r][c]-source[r][c])for r in range(4)for c in range(4))<1e-6
print('PASS: hand/finger translations and rotations survive Blender export; no pose/file writes.')
