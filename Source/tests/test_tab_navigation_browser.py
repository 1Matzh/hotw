# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Exercise the shipped templates with native component contracts in a browser."""
from pathlib import Path
import base64
import json,re,subprocess
root=Path(__file__).resolve().parents[1]
ui=root/'mod/ui/ui-vue/mods/hotw'
names=('HotwIcon','PassengerToggle','HotwSlider','HotwStickSurface','HotwAxes','ScaleControl','ColorWheel','CharacterColors','CharacterPanel','LeverCalibration','CalibrationMain')
sources={n:(ui/(n+'.vue')).read_text()for n in names}
templates={n:s.split('<template>',1)[1].split('<script setup>',1)[0].rsplit('</template>',1)[0]for n,s in sources.items()}
scripts={n:re.sub(r'^import .*$', '',s.split('<script setup>',1)[1].split('</script>',1)[0],flags=re.M)for n,s in sources.items()}
bindings={n:sorted(set(re.findall(r'\b[A-Za-z_$][\w$]*\b',s))-{'name'})for n,s in sources.items()}
css='\n'.join(m[1]for s in sources.values()for m in re.finditer(r'<style(?: scoped)?>(.*?)</style>',s,re.S))
characters=json.loads((root/'mod/hotw/characters.json').read_text(encoding='utf-8'))['characters']
for character in characters:
    portrait=root/'mod'/character['thumbnail'].lstrip('/')
    character['portrait']='data:image/png;base64,'+base64.b64encode(portrait.read_bytes()).decode()
code=(root/'tests/ui_categories_browser.js').read_text()
output=root/'experiments/ui-grip';output.mkdir(exist_ok=True,parents=True)
hub=root/'tools/hub'
hub_html=(hub/'index.html').read_text(encoding='utf-8')
for placeholder,name in [('HOTW_STYLES','hub.css'),('HOTW_SCRIPT','hub.js')]:
    hub_html=hub_html.replace(f'/* {placeholder} */',(hub/name).read_text(encoding='utf-8'))
version=re.search(r"^VERSION = '([0-9.]+)'$", (hub/'app.py').read_text(encoding='utf-8'), re.M)[1]
hub_html=hub_html.replace('HOTW_VERSION',version)
icon=(hub/'app_icon.png').read_bytes()
hub_html=hub_html.replace('<!-- HOTW_ICONS -->',(hub/'icons.svg').read_text(encoding='utf-8'))
hub_html=hub_html.replace('HOTW_ICON','data:image/png;base64,'+base64.b64encode(icon).decode())
font=(hub/'InterVariable.woff2').read_bytes()
hub_html=hub_html.replace('HOTW_FONT','data:font/woff2;base64,'+base64.b64encode(font).decode())
for key,value in {'CSS':css,'TEMPLATES':templates,'SCRIPTS':scripts,'BINDINGS':bindings,'CHARACTERS':characters,
                  'OUTPUT':output.as_posix(),'HUB_HTML':hub_html,'HUB_VERSION':version}.items():code=code.replace('__'+key+'__',json.dumps(value))
subprocess.run(['node'],input=code,text=True,check=True)
