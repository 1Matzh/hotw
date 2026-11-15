# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Unconfigured grips must not borrow another car or discover mesh contacts."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert not (root/'mod/lua/common/hotw/handDefaults.lua').exists()
assert 'lua/common/hotw/handDefaults.lua' not in (root/'package-files.txt').read_text()
for filename in ('wheelSettings.lua','leverSettings.lua'):
 source=(root/'mod/lua/common/hotw'/filename).read_text()
 for token in ('etkc_steer','etkc_shifter_A','hotw/handDefaults','compileCollada','findFiles','hand-geometry'):
  assert token not in source,(filename,token)
print('PASS: automatic grip helper removed from runtime/package; no ETK fallback or geometry discovery in wheel/lever settings.')
