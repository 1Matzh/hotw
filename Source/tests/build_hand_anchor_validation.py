"""Add an expiring native regression harness to a release ZIP, separately."""
from pathlib import Path
import argparse
import zipfile

root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('archive',type=Path)
parser.add_argument('--elbows',action='store_true',help='Test the lowered Bolide through both steering directions')
parser.add_argument('--pedal-loading',action='store_true',help='Test original automatic pedal discovery and its loading notification')
args=parser.parse_args()
target=root/'Dist/handsonthewheel-hand-anchor-test.zip'
extension='hotwPedalLoadingTest' if args.pedal_loading else 'hotwElbowTest' if args.elbows else 'hotwHandAnchorTest'
with zipfile.ZipFile(args.archive) as source, zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as out:
    for entry in source.infolist():
        data=source.read(entry)
        if entry.filename=='scripts/hotw/modScript.lua':
            data+=f"\nextensions.load('{extension}')\nsetExtensionUnloadMode('{extension}','manual')\n".encode()
        out.writestr(entry.filename,data)
    script='game_pedal_loading_validation.lua' if args.pedal_loading else 'game_elbow_validation.lua' if args.elbows else 'game_hand_anchor_validation.lua'
    out.writestr(f'lua/ge/extensions/{extension}.lua',(root/'Source/tests'/script).read_bytes())
    if args.elbows:
        out.writestr('hotw/testing/bolide_lowered_body.json',(root/'Source/tests/fixtures/bolide_lowered_body.json').read_bytes())
print(target)
