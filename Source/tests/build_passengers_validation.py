# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
import sys
from zipfile import ZipFile,ZIP_DEFLATED
root=Path(__file__).resolve().parents[2]
with ZipFile(root/'Dist/hotw-0.5.0.zip')as source,ZipFile(root/'Dist/hotw-tab-navigation-test.zip','w',ZIP_DEFLATED)as out:
    for n in source.infolist():
        data=source.read(n)
        if n.filename=='scripts/hotw/modScript.lua':data+=b"\nsetExtensionUnloadMode('hotwTabTest','manual')\nextensions.load('hotwTabTest')\n"
        out.writestr(n.filename,data)
    test=(root/'Source/tests/game_passengers_validation.lua').read_text(encoding='utf-8')
    if '--appearance' in sys.argv:
        test=(root/'Source/tests/game_passenger_mask_validation.lua').read_text(encoding='utf-8')
    if '--focus' in sys.argv:
        test=(root/'Source/tests/game_focus_clutch_validation.lua').read_text(encoding='utf-8')
    if '--performance' in sys.argv:
        test=(root/'Source/tests/game_audit_performance.lua').read_text(encoding='utf-8')
    if '--walking' in sys.argv:
        test=(root/'Source/tests/game_walking_rhd_validation.lua').read_text(encoding='utf-8')
    if '--probe' in sys.argv:
        test=(root/'Source/tests/game_native_pose_probe.lua').read_text(encoding='utf-8')
    if '--legacy-only' in sys.argv:
        test=test.replace("core_vehicles.replaceVehicle('etk800');stage=2;at=time", """p.clear()
   local ui=require('hotw/uiSettings');local settings=ui.state()
   settings.animation.headPhysics=true;settings.animation.headStraight=true;settings.general.enabled=true
   assert(ui.apply(settings).success)
   assert(p.setOptionLink('animation','headPhysics',true).success)
   for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='default').success)end
   replaceLegacy();stage=8;at=time""")
    out.writestr('lua/ge/extensions/hotwTabTest.lua',test.encode('utf-8'))
    ui='game_grid_audit.js' if '--walking' in sys.argv else 'game_passengers_ui.js'
    out.writestr('ui/ui-vue/mods/hotw/index.js',(root/'Source/tests'/ui).read_bytes())
print('Built passenger native integration package.')
