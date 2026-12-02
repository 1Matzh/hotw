# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
import sys
import json
from zipfile import ZipFile,ZIP_DEFLATED
root=Path(__file__).resolve().parents[2]
version=json.loads((root/'Source/mod/mod_info/handsonthewheel/info.json').read_text(encoding='utf-8'))['version']
archive=root/('Source/experiments/ui-grip/installed-before-validation.zip'if '--baseline-installed' in sys.argv else
              f'Dist/hotw-{version}-bundled-test.zip' if '--bundle-characters' in sys.argv else f'Dist/hotw-{version}.zip')
with ZipFile(archive)as source,ZipFile(root/'Dist/hotw-tab-navigation-test.zip','w',ZIP_DEFLATED)as out:
    for n in source.infolist():
        data=source.read(n)
        if '--materials-cook' in sys.argv and(n.filename.endswith('/materials.json')or n.filename=='hotw/fullbody.materials.json'):
            material=json.loads((root/'Source/mod'/n.filename).read_text(encoding='utf-8'))
            for mat in material.values():
                for stage in mat.get('Stages',[]):
                    for key,value in list(stage.items()):
                        if key.endswith('Map')and isinstance(value,str)and value.endswith('.png')and(root/'Source/mod'/value.lstrip('/')).with_suffix('.dds').exists():stage[key]=value[:-4]+'.dds'
            data=json.dumps(material).encode('utf-8')
        if n.filename=='scripts/hotw/modScript.lua':data+=b"\nsetExtensionUnloadMode('hotwTabTest','manual')\nextensions.load('hotwTabTest')\n"
        out.writestr(n.filename,data)
    test=(root/'Source/tests/game_passengers_validation.lua').read_text(encoding='utf-8')
    if '--appearance' in sys.argv:
        test=(root/'Source/tests/game_passenger_appearance_validation.lua').read_text(encoding='utf-8')
    if '--focus' in sys.argv:
        test=(root/'Source/tests/game_focus_clutch_validation.lua').read_text(encoding='utf-8')
    if '--performance' in sys.argv:
        test=(root/'Source/tests/game_audit_performance.lua').read_text(encoding='utf-8')
    if '--walking' in sys.argv:
        test=(root/'Source/tests/game_walking_rhd_validation.lua').read_text(encoding='utf-8')
    if '--probe' in sys.argv:
        test=(root/'Source/tests/game_native_pose_probe.lua').read_text(encoding='utf-8')
    if '--materials' in sys.argv or '--materials-cook' in sys.argv or '--appearance-final' in sys.argv:
        test=(root/'Source/tests/game_material_review.lua').read_text(encoding='utf-8')
    if '--appearance-final' in sys.argv:test=test.replace('local uiReview=false','local uiReview=true')
    if '--skin-lighting' in sys.argv:test=(root/'Source/tests/game_skin_lighting_review.lua').read_text(encoding='utf-8')
    if '--electric-cameras' in sys.argv:test=(root/'Source/tests/game_electric_cameras.lua').read_text(encoding='utf-8-sig')
    if '--native-seat-profile' in sys.argv:test=(root/'Source/tests/game_native_seat_profile.lua').read_text(encoding='utf-8-sig')
    if '--seat-profile-proof' in sys.argv:test=test.replace('local proof=false','local proof=true')
    if '--empty-native-seats' in sys.argv:test=(root/'Source/tests/game_empty_native_seats.lua').read_text(encoding='utf-8-sig')
    if '--replay-visibility' in sys.argv:test=(root/'Source/tests/game_replay_visibility.lua').read_text(encoding='utf-8-sig')
    if '--replay-material' in sys.argv:test=(root/'Source/tests/game_replay_material_validation.lua').read_text(encoding='utf-8')
    if '--hidden-cameras' in sys.argv:test=(root/'Source/tests/game_hidden_cameras.lua').read_text(encoding='utf-8')
    if '--validate-visibility' in sys.argv:test=test.replace('local validate=false','local validate=true')
    if '--occupant-probe' in sys.argv or '--occupant-validation' in sys.argv:test=(root/'Source/tests/game_occupant_seat_probe.lua').read_text(encoding='utf-8')
    if '--occupant-validation' in sys.argv:test=test.replace('local validating=false','local validating=true')
    if '--rear-profile' in sys.argv:test=(root/'Source/tests/game_rear_performance.lua').read_text(encoding='utf-8-sig')
    if '--rear-fixed' in sys.argv:test=test.replace("local variant='baseline'","local variant='inertial-fixed'")
    if '--rear-stress' in sys.argv:
        test=test.replace("local modes={'driver_orbit','front_orbit','rear_orbit','rear_free','rear_no_mask','rear_static','rear_no_bob','rear_no_collision','rear_default'}", "local modes={'rear_orbit','rear_collision','rear_no_collision','rear_no_mask','rear_static','rear_free','rear_driving'}")
        test=test.replace('ui.animation.headMovement=false','ui.animation.headMovement=true')
        test=test.replace("  assert(p.setSeat(chosen.id,true).success)","  for _,s in ipairs(p.state().seats)do if not s.driver and s.available then assert(p.setSeat(s.id,true).success)end end")
        test=test.replace("nextStage(3)","local v=be:getPlayerVehicle(0);core_camera.setDefaultRotation(v:getID(),vec3(180,-12,0));core_camera.setDistance(v:getID(),3);if mode=='rear_driving'then v:queueLuaCommand([[electrics.setIgnitionLevel(2);input.event('parkingbrake',0,1);controller.mainController.setState({grb_bhv='arcade',grb_mde='D'});input.event('throttle',.6,1)]])end;nextStage(3)")
        test=test.replace("local function restore()", "local function restore()\n local v=be:getPlayerVehicle(0);if v then v:queueLuaCommand([[input.event('throttle',0,1)]])end")

    if '--rear-final' in sys.argv:test=test.replace("{'rear_orbit','rear_collision','rear_no_collision','rear_no_mask','rear_static','rear_free','rear_driving'}","{'rear_orbit','rear_no_mask','rear_static','rear_free','rear_driving'}")
    if '--rear-quick' in sys.argv:test=test.replace("{'rear_orbit','rear_no_mask','rear_static','rear_free','rear_driving'}","{'rear_orbit','rear_free','rear_driving'}")
    if '--rear-pair' in sys.argv:
        test=test.replace("local modes={'rear_orbit','rear_free','rear_driving'}", "local modes={'rear_orbit','rear_free','rear_static','rear_no_mask'}")
        test=test.replace("  for _,s in ipairs(p.state().seats)do if not s.driver and s.available then assert(p.setSeat(s.id,true).success)end end", "  local n=0;for _,s in ipairs(p.state().seats)do if not s.driver and s.available and s.row>1 then n=n+1;local wanted=n==1 and 'robocop'or'dummy_robot';for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id==wanted).success)end;assert(p.setSeat(s.id,true).success)end end")
    if '--rear-drive' in sys.argv:test=(root/'Source/tests/game_rear_driving.lua').read_text(encoding='utf-8')
    if '--seat-registration-stress' in sys.argv:test=test.replace('switches<12','switches<4').replace('stage==5 and time-at>10','stage==5 and time-at>6').replace('stage==7 and time-at>10','stage==7 and time-at>6')
    if '--rear-observe' in sys.argv:test=test.replace('stage==17 and time-at>1','stage==17 and time-at>65')
    if '--paddle-cleanup' in sys.argv:test=(root/'Source/tests/game_paddle_cleanup.lua').read_text(encoding='utf-8')
    if '--passenger-idle' in sys.argv:test=(root/'Source/tests/game_passenger_idle.lua').read_text(encoding='utf-8-sig')
    if '--rear-graph' in sys.argv:
        test=test.replace("   core_camera.setByName(0,'free',false);advance(3)","   togglePerformanceGraph();result.graph=true;core_camera.setByName(0,'free',false);advance(3)")
        test=test.replace(' simTimeAuthority.pause(false);result.success=', ' if result.graph then togglePerformanceGraph();result.graph=false end;simTimeAuthority.pause(false);result.success=')
        test=test.replace("c.id=='default'", "c.id=='robocop'")
        test=test.replace("   for _,seat in ipairs(p.state().seats)do if not seat.driver then assert(p.setSeat(seat.id,seat.id=='FR'or seat.id=='RL').success)end end", "   for _,seat in ipairs(p.state().seats)do if not seat.driver then local enabled=seat.id=='RL'or seat.id=='RR';local wanted=seat.id=='RL'and'robocop'or'dummy_robot';for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id==wanted).success)end;assert(p.setSeat(seat.id,enabled).success)end end")

    if '--head-speed' in sys.argv:test=(root/'Source/tests/game_head_response.lua').read_text(encoding='utf-8-sig')
    if '--eyes' in sys.argv:test=(root/'Source/tests/game_eye_validation.lua').read_text(encoding='utf-8')
    if '--eye-toggle' in sys.argv:test=(root/'Source/tests/game_eye_toggle.lua').read_text(encoding='utf-8')
    if '--legacy-only' in sys.argv:
        test=test.replace("core_vehicles.replaceVehicle('etk800');stage=2;at=time", """p.clear()
   local ui=require('hotw/uiSettings');local settings=ui.state()
   settings.animation.headPhysics=true;settings.animation.headStraight=true;settings.general.enabled=true
   assert(ui.apply(settings).success)
   assert(p.setOptionLink('animation','headPhysics',true).success)
   for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='default').success)end
   replaceLegacy();stage=8;at=time""")
    if '--materials-cook' in sys.argv:
        ref='hotw/characters/robocop/pbr/glove-albedo.color.png'
        out.writestr(ref,(root/'Source/mod'/ref).read_bytes())
    out.writestr('lua/ge/extensions/hotwTabTest.lua',test.encode('utf-8'))
    ui='game_passenger_icon_ui.js' if '--appearance-final' in sys.argv else 'game_grid_audit.js' if '--walking' in sys.argv else 'game_passengers_ui.js'
    if '--eye-toggle' in sys.argv:ui='game_eye_toggle_ui.js'
    out.writestr('ui/ui-vue/mods/hotw/index.js',(root/'Source/tests'/ui).read_bytes())
print('Built passenger native integration package.')
