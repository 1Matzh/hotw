# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Contributions to HOTW are allowed under the HOTW Code Use and Contribution License.
# See LICENSE or the packaged hotw/code-license.txt for the full terms.
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
root=Path(__file__).resolve().parents[2]
with ZipFile(root/'Dist/hotw-hdr-probe.zip','w',ZIP_DEFLATED)as target:
    target.writestr('scripts/hotwHdrProbe/modScript.lua',"setExtensionUnloadMode('hotwHdrProbe','manual')\nextensions.load('hotwHdrProbe')\n")
    target.writestr('lua/ge/extensions/hotwHdrProbe.lua',(root/'Source/tests/game_hdr_probe.lua').read_bytes())
    target.writestr('mod_info/hotwHdrProbe/info.json','{"name":"HOTW temporary HDR diagnostics","author":"HOTW development","version":"0.0.0"}')
print('Built small temporary HDR probe; normal HOTW is unchanged.')
