# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Move the optional network/catalog integration outside the standalone mod."""
from pathlib import Path
import json, shutil

ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / 'Source/mod'
ADDON = ROOT / 'Source/addons/hotw-hub/mod'
ADDON.mkdir(parents=True, exist_ok=True)
for relative in ('lua/common/hotw/hubBridge.lua', 'lua/common/hotw/hubValidation.lua'):
    source, target = MOD / relative, ADDON / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.exists(): shutil.move(source, target)
source, target = MOD / 'hotw/hub', ADDON / 'hotw/hub'
if source.exists():
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(source, target)
old = MOD / 'lua/common/hotw/characterHub.lua'
addon_client = ADDON / 'lua/common/hotw/hubAddon.lua'
if not addon_client.exists():
    text = old.read_text(encoding='utf-8')
    text = text.replace('return M', "function M.stop()bridge.stop()end\nfunction M.step()bridge.step()end\nreturn M")
    addon_client.write_text(text, encoding='utf-8')
for relative in ('lua/ge/extensions/hotw.lua',):
    path = MOD / relative
    text = path.read_text(encoding='utf-8').replace("require('hotw/hubBridge').stop()", 'characterHub.stop()').replace("require('hotw/hubBridge').step()", 'characterHub.step()')
    path.write_text(text, encoding='utf-8')
path = MOD / 'lua/common/hotw/characters.lua'
text = path.read_text(encoding='utf-8').replace('characters=deepcopy(catalog)}', "characters=deepcopy(catalog),hubAvailable=require('hotw/characterHub').available()}")
path.write_text(text, encoding='utf-8')
path = ROOT / 'Source/tools/Build.ps1'
text = path.read_text(encoding='utf-8').replace('[switch]$BundleCharacters=$true', '[switch]$BundleCharacters=$false')
text = text.replace("(Join-Path $modRoot 'hotw/hub')", "(Join-Path $projectRoot 'Source/addons/hotw-hub/mod/hotw/hub')")
path.write_text(text, encoding='utf-8')
path = ROOT / 'Source/tools/prepare_runtime_package.py'
text = path.read_text(encoding='utf-8').replace("needed={'hotw/hub/app_icon.png'}", 'needed=set()')
path.write_text(text, encoding='utf-8')
path = ROOT / 'Source/tools/hub/index.html'
text = path.read_text(encoding='utf-8').replace('data-icon="coffee"', 'data-icon="heart"')
text = text.replace('<symbol id="icon-coffee"', '<symbol id="icon-coffee"')
if 'id="icon-heart"' not in text:
    text = text.replace('<symbol id="icon-coffee"', '<symbol id="icon-heart" viewBox="0 0 24 24"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8Z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></symbol>\n<symbol id="icon-coffee"')
path.write_text(text, encoding='utf-8')
marker = ADDON / 'hotw/hub/addon.json'
marker.write_text(json.dumps({'schema': 1, 'id': 'hotw-hub', 'protocol': 1, 'skeleton': 'hotw-humanoid-v4'}, indent=2)+'\n', encoding='utf-8')
info = ADDON / 'mod_info/hotw-hub/info.json'
info.parent.mkdir(parents=True, exist_ok=True)
info.write_text(json.dumps({'name': 'HOTW Hub Addon', 'author': '1Matzh', 'version': '1.0.0', 'description': 'Optional character catalog and download manager for Hands on the Wheel. Requires HOTW 1.0.0 or later.'}, indent=2)+'\n', encoding='utf-8')
print('Optional Hub integration moved to', ADDON)
