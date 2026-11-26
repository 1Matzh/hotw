# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh
# SPDX-License-Identifier: MIT
"""Bundle the local Hub interface and stage browser validation assets."""
from pathlib import Path
import shutil
import sys
HERE=Path(__file__).resolve().parent
ASSETS=('index.html','hub.css','hub.js','web-library.js','game-files.js','credits.js','addon-update.js','addon-version.json','update-key.json','languages.json','app_icon.png','InterVariable.woff2','Inter-OFL.txt','LICENSE')
def build(output):
    output=Path(output).resolve()
    assert output!=HERE
    output.mkdir(parents=True,exist_ok=True)
    for name in ASSETS:shutil.copy2(HERE/name,output/name)
    print(output)
if __name__=='__main__':build(sys.argv[1])
