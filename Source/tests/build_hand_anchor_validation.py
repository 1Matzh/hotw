# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Add an expiring native regression harness to a release ZIP, separately."""
from pathlib import Path
import argparse
import zipfile

root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('archive',type=Path)
parser.add_argument('--shifts',action='store_true',help='Test 0.4.0 imported shift animation and vehicle events')
parser.add_argument('--replay-shifts',action='store_true',help='Record and replay native lever/paddle transactions, pauses and seeks')
parser.add_argument('--cvt-shifts',action='store_true',help='Test real Aurata CVT selector events and continuous ratio changes')
parser.add_argument('--cvt-vehicles',type=Path,help='Additional CVT model/config pairs, with optional observer-only checks')
parser.add_argument('--interface',action='store_true',help='Test 0.4.0 section navigation and calibration UI (use with --shifts)')
parser.add_argument('--motion-mask',action='store_true',help='Native blur restoration, +/-120 degree grips and editor regression')
parser.add_argument('--mask-overlay',action='store_true',help='Focused native coverage overlay with blur on/off')
parser.add_argument('--mask-edges-baseline',type=Path,help='Compare mask edges against an earlier release ZIP')
parser.add_argument('--shifter-targets',action='store_true',help='Inspect official node, floor and column shifter references')
parser.add_argument('--shifter-columns',action='store_true',help='Focus shifter target regression on column selectors')
parser.add_argument('--shifter-cases',type=Path,help='Explicit model/config pairs for focused target validation')
parser.add_argument('--elbows',action='store_true',help='Test the lowered Bolide through both steering directions')
parser.add_argument('--head-look',action='store_true',help='Test bounded head tracking and calibration UI in the native engine')
parser.add_argument('--compat-040',action='store_true',help='Inspect the native 0.40 occupant and renderer APIs')
parser.add_argument('--seat',action='store_true',help='Test the Percheron suspended seat/cabin under braking')
parser.add_argument('--pedal-loading',action='store_true',help='Test original automatic pedal discovery and its loading notification')
parser.add_argument('--pedal-props',action='store_true',help='Test direct native pedal references on unknown mod meshes')
parser.add_argument('--official-pedals',action='store_true',help='Use the new Percheron and manual Pigeon in the pedal regression')
parser.add_argument('--character-colors',action='store_true',help='Test independent character color domains and native UI')
parser.add_argument('--sizes',action='store_true',help='Test character sizes and manual feet with no detected pedals')
args=parser.parse_args()
if args.official_pedals and not args.pedal_props:
    parser.error('--official-pedals requires --pedal-props')
if args.cvt_vehicles and not args.cvt_shifts:
    parser.error('--cvt-vehicles requires --cvt-shifts')
target=root/'Dist/handsonthewheel-hand-anchor-test.zip'
extension='hotwCharacterColorsTest' if args.character_colors else 'hotwPedalPropTest' if args.pedal_props else 'hotwPedalLoadingTest' if args.pedal_loading else 'hotwElbowTest' if args.elbows else 'hotwHandAnchorTest'
with zipfile.ZipFile(args.archive) as source, zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as out:
    for entry in source.infolist():
        data=source.read(entry)
        if entry.filename=='scripts/hotw/modScript.lua':
            data+=f"\nsetExtensionUnloadMode('{extension}','manual')\nextensions.load('{extension}')\n".encode()
        out.writestr(entry.filename,data)
    script='game_seat_validation.lua' if args.seat else 'game_040_validation.lua' if args.compat_040 else 'game_character_colors_validation.lua' if args.character_colors else 'game_pedal_prop_validation.lua' if args.pedal_props else 'game_pedal_loading_validation.lua' if args.pedal_loading else 'game_elbow_validation.lua' if args.elbows else 'game_hand_anchor_validation.lua'
    if args.shifts: script='game_shift_validation.lua'
    if args.replay_shifts: script='game_replay_shift_validation.lua'
    if args.interface: script='game_interface_validation.lua'
    if args.motion_mask: script='game_motion_mask_validation.lua'
    if args.mask_overlay: script='game_mask_overlay_validation.lua'
    if args.mask_edges_baseline:
        script='game_mask_edges_validation.lua'
        with zipfile.ZipFile(args.mask_edges_baseline) as baseline:
            old_path='shaders/common/postFx/hotw/'
            test_path=old_path+'testing/edges-baseline/'
            module=baseline.read('lua/common/hotw/motionBlurMask.lua').decode()
            module=module.replace("local prefix='HOTWMotionBlur'","local prefix='HOTWEdgeBaseline'").replace(old_path,test_path)
            out.writestr('hotw/testing/mask-baseline.lua',module)
            for name in baseline.namelist():
                if name.startswith(old_path)and name.endswith('.hlsl'):
                    out.writestr(name.replace(old_path,test_path),baseline.read(name).replace(old_path.encode(),test_path.encode()))
    if args.shifter_targets: script='game_shifter_targets_validation.lua'
    if args.cvt_shifts: script='game_cvt_shift_validation.lua'
    if args.sizes:
        script='game_size_validation.lua'
        out.writestr('ui/ui-vue/mods/hotw/index.js',(root/'Source/tests/game_size_ui.js').read_bytes())
    if args.cvt_vehicles: out.writestr('hotw/testing/cvt-vehicles.json',args.cvt_vehicles.read_bytes())
    if args.shifter_columns:
        import json
        out.writestr('hotw/testing/shifter-cases.json',json.dumps([['roamer','v8'],['miramar','base_ute_M'],['miramar','ute_export_M_late'],['utv','base'],['rockbouncer','rock_crawler'],['pickup','d10_4wd_A']]))
    elif args.shifter_cases:
        out.writestr('hotw/testing/shifter-cases.json',args.shifter_cases.read_bytes())
    out.writestr(f'lua/ge/extensions/{extension}.lua',(root/'Source/tests'/script).read_bytes())
    if args.motion_mask:
        import subprocess
        previous=subprocess.run(['git','show','HEAD:Source/mod/lua/common/hotw/shiftAnimation.lua'],cwd=root,capture_output=True,check=True).stdout
        out.writestr('hotw/testing/previous_shift.lua',previous)
    if args.shifts:
        import json
        with zipfile.ZipFile('G:/SteamLibrary/steamapps/common/BeamNG.drive/content/vehicles/etkc.zip') as vehicles:
            config=json.loads(vehicles.read('vehicles/etkc/race_DCT.pc'))
        config['parts']['etk_transmission']='etk_transmission_6M_sq'
        config['parts']['etkc_shifter_race']='etkc_shifter_race_sq'
        out.writestr('hotw/testing/etk-sequential.pc',json.dumps(config))
        out.writestr('ui/ui-vue/mods/hotw/index.js',(root/'Source/tests/game_visibility_options_ui.js').read_bytes())
    if args.official_pedals:
        import json
        out.writestr('hotw/testing/pedal-cases.json',json.dumps([{'model':'percheron','official':True},{'model':'pigeon','official':True}]))
    if args.head_look:
        out.writestr('hotw/testing/head-look.json','{"enabled":true}')
        out.writestr('ui/ui-vue/mods/hotw/index.js',(root/'Source/tests/game_head_look_ui.js').read_bytes())
    elif args.character_colors:
        out.writestr('ui/ui-vue/mods/hotw/index.js',(root/'Source/tests/game_character_colors_ui.js').read_bytes())
    elif args.pedal_loading:
        out.writestr('ui/ui-vue/mods/hotw/index.js',(root/'Source/tests/game_icons_ui.js').read_bytes())
    elif args.pedal_props:
        out.writestr('ui/ui-vue/mods/hotw/index.js',"import {useBridge} from '@/bridge'\nexport function onLoad(){useBridge().events.on('HotwDriveTestResume',()=>window.bngVue.gotoGameState('play'))}\n")
    if args.elbows:
        out.writestr('hotw/testing/bolide_lowered_body.json',(root/'Source/tests/fixtures/bolide_lowered_body.json').read_bytes())
print(target)
