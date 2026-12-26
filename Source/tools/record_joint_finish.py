# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Keep the source and staging metadata aligned after the cuff topology edit."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver'
raw_path=ROOT/'temp/humanoid-export/bind.json';raw=json.loads(raw_path.read_text())
# The current export predates the metadata-only exporter addition; the values
# below are the planes recorded by finish_glove_cuffs in this exact saved blend.
if not raw.get('gloveCuffCuts'):
    raw['gloveCuffCuts']=[{'side':'L','cutBehindWristMetres':.024327973678940906}, {'side':'R','cutBehindWristMetres':.024002759444760158}]
    raw_path.write_text(json.dumps(raw,separators=(',',':')),encoding='utf-8')
active_path=ASSET/'active-review.json';active=json.loads(active_path.read_text())
active['sha256']=hashlib.sha256((ASSET/active['blend']).read_bytes()).hexdigest();active['installed']=False
active['scope']='Shared humanoid with clean glove-only visibility seams, original 1K painting and UV domains preserved'
active_path.write_text(json.dumps(active,indent=2)+'\n',encoding='utf-8')
# Keep the retained animation provenance only in the animation archive, rather
# than referencing an old vehicle mesh in a runtime grip descriptor.
grip=ROOT/'Source/mod/hotw/motion/grip.json';data=json.loads(grip.read_text())
if data.get('source','').endswith('STEER_HR'):
    provenance=ROOT/'Source/animations/Imported_Reference/grip-provenance.json'
    if not provenance.exists():provenance.write_text(json.dumps({k:data[k]for k in('source','rimMesh')if k in data},indent=2)+'\n')
    data['source']='Retained steering animation contact reference';data.pop('rimMesh',None)
    grip.write_text(json.dumps(data,indent=2)+'\n')
print('Joint finish source metadata updated')
