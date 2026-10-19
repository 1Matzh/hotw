from pathlib import Path
import argparse, zipfile
root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('archive',type=Path)
args=parser.parse_args()
target=root/'Dist/handsonthewheel-performance-test.zip'
target.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(args.archive) as source, zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as out:
    for entry in source.infolist():
        data=source.read(entry)
        if entry.filename=='scripts/hotw/modScript.lua':
            data+=b"\nsetExtensionUnloadMode('hotwPerformanceTest','manual')\nextensions.load('hotwPerformanceTest')\n"
        out.writestr(entry.filename,data)
    out.writestr('lua/ge/extensions/hotwPerformanceTest.lua',(root/'Source/tests/game_performance.lua').read_bytes())
print(target)
