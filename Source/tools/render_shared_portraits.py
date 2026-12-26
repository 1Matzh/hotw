# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Use the same crop, background and projection for every catalog portrait."""
from pathlib import Path
import argparse,json
from render_character_portraits import render,from_dae
ROOT=Path(__file__).resolve().parents[2];MOD=ROOT/'Source/mod'
p=argparse.ArgumentParser();p.add_argument('--only',nargs='+',default=['default']);a=p.parse_args()
for c in json.loads((MOD/'hotw/characters.json').read_text())['characters']:
 if c['id']not in a.only:continue
 folder=(MOD/c['model'].lstrip('/')).parent
 render(from_dae(folder),MOD/c['thumbnail'].lstrip('/'),resolution=1024)
 print('STANDARD PORTRAIT',c['id'],flush=True)
