# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
import argparse, zipfile
root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('archive',type=Path)
parser.add_argument('--release-comparison',action='store_true')
args=parser.parse_args()
target=root/'Dist/handsonthewheel-performance-test.zip'
target.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(args.archive) as source, zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as out:
    for entry in source.infolist():
        data=source.read(entry)
        if entry.filename=='scripts/hotw/modScript.lua':
            data+=b"\nsetExtensionUnloadMode('hotwPerformanceTest','manual')\nextensions.load('hotwPerformanceTest')\n"
        out.writestr(entry.filename,data)
    script='game_release_performance.lua' if args.release_comparison else 'game_performance.lua'
    out.writestr('lua/ge/extensions/hotwPerformanceTest.lua',(root/'Source/tests'/script).read_bytes())
print(target)
