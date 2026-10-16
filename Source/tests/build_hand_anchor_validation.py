"""Add an expiring native regression harness to a release ZIP, separately."""
from pathlib import Path
import argparse
import zipfile

root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('archive',type=Path)
args=parser.parse_args()
target=root/'Dist/handsonthewheel-hand-anchor-test.zip'
with zipfile.ZipFile(args.archive) as source, zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as out:
    for entry in source.infolist():
        data=source.read(entry)
        if entry.filename=='scripts/hotw/modScript.lua':
            data+=b"\nextensions.load('hotwHandAnchorTest')\nsetExtensionUnloadMode('hotwHandAnchorTest','manual')\n"
        out.writestr(entry.filename,data)
    out.writestr('lua/ge/extensions/hotwHandAnchorTest.lua',(root/'Source/tests/game_hand_anchor_validation.lua').read_bytes())
print(target)
