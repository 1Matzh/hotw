# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Pin a native candidate and two legacy controls for the same in-car views."""
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[2];MOD=ROOT/'Source/mod'
catalog=json.loads((MOD/'hotw/characters.json').read_text())
entries={v['id']:v for v in catalog['characters']}
legacy=dict(entries['default'],id='legacy_fit',name='Legacy fit control',model='/hotw/rigged/fullbody.dae',meshes='/hotw/rigged/fullbody.json',feet='/hotw/rigged/feet.json',materials='/hotw/fullbody.materials.json',nativeReady=False)
catalog['characters']=[entries['default'],entries['senna'],legacy]
paths=list((MOD/'lua/common/hotw').glob('*.lua'))+list((MOD/'hotw/original').rglob('*'))+list((MOD/'hotw/characters/senna').rglob('*'))
paths +=[MOD/entries['senna']['thumbnail'].lstrip('/')]
overlay={p.relative_to(MOD).as_posix():p.read_bytes()for p in paths if p.is_file()}
overlay['hotw/characters.json']=json.dumps(catalog).encode()
overlay['lua/ge/extensions/hotwOriginalValidation.lua']=(ROOT/'Source/tests/game_proportion_validation.lua').read_bytes()
with ZipFile(ROOT/'Dist/hotw-100.zip')as source,ZipFile(ROOT/'Dist/hotw-original-driver-test.zip','w',ZIP_DEFLATED)as target:
 for name in source.namelist():
  if name in overlay:continue
  data=source.read(name)
  if name=='scripts/hotw/modScript.lua':data+=b"\nextensions.load('hotwOriginalValidation')\nsetExtensionUnloadMode('hotwOriginalValidation','manual')\n"
  target.writestr(name,data)
 for name,data in overlay.items():target.writestr(name,data)
print('Private in-car proportion diagnostic ready; game files unchanged.')
