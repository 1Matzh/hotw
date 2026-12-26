# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Cook the additional character and refresh the complete outgoing catalog."""
from pathlib import Path
from PIL import Image
from prepare_humanoid_assets import encode_dds
from render_character_portraits import from_dae,render
from prepare_runtime_package import prepare
from export_character_catalog import export
ROOT=Path(__file__).resolve().parents[2];folder=ROOT/'Source/mod/hotw/characters/takumi'
for path in folder.rglob('*.png'):
    if path.name=='thumbnail.png':continue
    kind='normal'if '.normal.'in path.name else'color';image=Image.open(path).convert('RGB'if kind=='normal'else'RGBA')
    if max(image.size)>2048:
        image.thumbnail((2048,2048),Image.Resampling.LANCZOS);image.save(path,optimize=True)
        encode_dds(path.with_suffix('.dds'),image,kind)
portrait=ROOT/'Source/mod/ui/ui-vue/mods/hotw/assets/characters/takumi.png';render(from_dae(folder),portrait,resolution=1024)
prepare();export(ROOT/'Dist/hotw-character-catalog')
print('All nine downloadable characters exported on the shared rig',flush=True)
