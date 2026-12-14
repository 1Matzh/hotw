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
names=('HotwIcon','PassengerToggle','HotwSlider','HotwStickSurface','HotwAxes','HotwSelect','ScaleControl','ColorWheel','CharacterColors','SupportProject','HubConnection','CharacterPanel','LeverCalibration','TargetPicker','FeetCalibration','CalibrationMain')
sources={n:(ui/(n+'.vue')).read_text(encoding="utf-8")for n in names}
templates={n:s.split('<template>',1)[1].split('<script setup>',1)[0].rsplit('</template>',1)[0]for n,s in sources.items()}
scripts={n:re.sub(r'^import .*$', '',s.split('<script setup>',1)[1].split('</script>',1)[0],flags=re.M)for n,s in sources.items()}
for name, source in sources.items():
    imports=re.search(r"import\s*\{([^}]+)\}\s*from ['\"]vue['\"]",source)
    if imports and 'inject' in {item.strip() for item in imports[1].split(',')}:
        scripts[name]='const {inject}=Vue;\n'+scripts[name]
bindings={n:sorted(set(re.findall(r'\b[A-Za-z_$][\w$]*\b',s))-{'name'})for n,s in sources.items()}
css='\n'.join(m[1]for s in sources.values()for m in re.finditer(r'<style(?: scoped)?>(.*?)</style>',s,re.S))
characters=json.loads((root/'mod/hotw/characters.json').read_text(encoding='utf-8'))['characters']
for character in characters:
    portrait=root/'mod'/character['thumbnail'].lstrip('/')
    character['portrait']='data:image/png;base64,'+base64.b64encode(portrait.read_bytes()).decode()
code=(root/'tests/ui_categories_browser.js').read_text(encoding="utf-8")
output=root/'experiments/ui-grip';output.mkdir(exist_ok=True,parents=True)
hub=root/'tools/hub'
languages=json.loads((hub/'languages.json').read_text(encoding='utf-8'))
version=json.loads((root/'mod/mod_info/handsonthewheel/info.json').read_bytes())['version']
for key,value in {'CSS':css,'TEMPLATES':templates,'SCRIPTS':scripts,'BINDINGS':bindings,'CHARACTERS':characters,
                  'OUTPUT':output.as_posix(),'LANGUAGES':languages,'MOD_VERSION':f'v{version}',
                  'AUTHORFORMAT':'function formatAuthors'+(ui/'i18n.js').read_text(encoding='utf-8').split('export function formatAuthors',1)[1]}.items():code=code.replace('__'+key+'__',json.dumps(value))
subprocess.run(['node'],input=code,encoding='utf-8',check=True)
