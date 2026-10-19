"""Add an expiring native regression harness to a release ZIP, separately."""
from pathlib import Path
import argparse
import zipfile

root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('archive',type=Path)
parser.add_argument('--elbows',action='store_true',help='Test the lowered Bolide through both steering directions')
parser.add_argument('--head-look',action='store_true',help='Test bounded head tracking and calibration UI in the native engine')
parser.add_argument('--pedal-loading',action='store_true',help='Test original automatic pedal discovery and its loading notification')
parser.add_argument('--pedal-props',action='store_true',help='Test direct native pedal references on unknown mod meshes')
parser.add_argument('--character-colors',action='store_true',help='Test independent character color domains and native UI')
args=parser.parse_args()
target=root/'Dist/handsonthewheel-hand-anchor-test.zip'
extension='hotwCharacterColorsTest' if args.character_colors else 'hotwPedalPropTest' if args.pedal_props else 'hotwPedalLoadingTest' if args.pedal_loading else 'hotwElbowTest' if args.elbows else 'hotwHandAnchorTest'
with zipfile.ZipFile(args.archive) as source, zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as out:
    for entry in source.infolist():
        data=source.read(entry)
        if entry.filename=='scripts/hotw/modScript.lua':
            data+=f"\nextensions.load('{extension}')\nsetExtensionUnloadMode('{extension}','manual')\n".encode()
        out.writestr(entry.filename,data)
    script='game_character_colors_validation.lua' if args.character_colors else 'game_pedal_prop_validation.lua' if args.pedal_props else 'game_pedal_loading_validation.lua' if args.pedal_loading else 'game_elbow_validation.lua' if args.elbows else 'game_hand_anchor_validation.lua'
    out.writestr(f'lua/ge/extensions/{extension}.lua',(root/'Source/tests'/script).read_bytes())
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
