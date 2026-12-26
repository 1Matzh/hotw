# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Prepare print variants without modifying the original game artwork."""
from pathlib import Path
from shutil import copyfile
from PIL import Image
import numpy as np
import json

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'temp/driver-retouch'
DECALS = ROOT / 'Source/assets/hotw_driver/reference-suit/decals'
WORK.mkdir(parents=True, exist_ok=True)
copyfile(Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/ui/ui-vue/src/assets/images/beamngdrive.png'), WORK / 'beamngdrive.png')
beam = Image.open(WORK / 'beamngdrive.png').convert('RGBA')
pixels = np.array(beam)
orange = pixels[(pixels[:,:,0] > 180) & (pixels[:,:,1] > 50) & (pixels[:,:,1] < 190) & (pixels[:,:,2] < 90) & (pixels[:,:,3] > 240)][:,:3]
assert len(orange)
rgb = tuple(int(v) for v in np.median(orange, axis=0))
for name in ('nomi', 'gripall', 'etk'):
    im = Image.open(DECALS / (name + '-color.png')).convert('RGBA')
    a = np.array(im)
    # Recover white source ink and discard the previously added black keyline.
    mask = a[:,:,:3].min(axis=2).astype(float) / 255 * a[:,:,3] / 255
    clean = Image.new('RGBA', im.size, rgb + (255,))
    clean.putalpha(Image.fromarray(np.uint8(np.clip(mask, 0, 1) * 255)))
    clean.save(WORK / (name + '-orange.png'))
author = Image.open(ROOT / 'Source/assets/driver_brand_sources/1m-logo.png').convert('RGBA')
author = author.crop(author.getchannel('A').getbbox())
author.thumbnail((1024, 1024))
author.save(WORK / 'author-original.png')
(WORK / 'print-policy.json').write_text(json.dumps({'whiteInkOnWhiteCloth': list(rgb), 'orangeSample': 'Official BeamNG.drive wordmark', 'addedOutlines': False, 'authorPlacement': 'Black belt, below BeamNG.drive', 'otherMarks': 'Original game colors'}, indent=2))
print('Print variants ready. BeamNG orange:', rgb)
