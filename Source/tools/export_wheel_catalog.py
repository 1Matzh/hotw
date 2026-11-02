# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Index installed official JBeam wheels without copying any vehicle assets."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import re

ROOT = Path(__file__).resolve().parents[1]
TOKEN = re.compile(r'\s+|//[^\r\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|[{}\[\]:,]|[^\s{}\[\]:,"]+')
AUXILIARY = re.compile(r'(?<!steer_)paddle|shaft|column|steerwheel_hub|steering_?rod|steering_joint|_logo|_badge|_buttons(?:_|$)|_base$|_trim(?:_|$)', re.I)

def decode_jbeam(text):
    # JBeam allows comments, trailing commas and even omitted commas.
    tokens = [m.group() for m in TOKEN.finditer(text) if not m.group().isspace() and not m.group().startswith(('//', '/*'))]
    index = 0
    def value():
        nonlocal index
        token = tokens[index]; index += 1
        if token in ('{', '['):
            result = {} if token == '{' else []
            end = '}' if token == '{' else ']'
            while tokens[index] != end:
                if tokens[index] == ',': index += 1; continue
                item = value()
                if token == '{':
                    assert tokens[index] == ':'
                    index += 1
                    result[item] = value()
                else: result.append(item)
            index += 1
            return result
        if re.fullmatch(r'-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?', token): return float(token)
        try: return json.loads(token)
        except ValueError as exc: raise ValueError(f'Invalid token {token!r}') from exc
    result = value()
    assert index == len(tokens), 'Unexpected trailing JBeam tokens'
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', type=Path, default=Path('G:/SteamLibrary/steamapps/common/BeamNG.drive'))
    args = parser.parse_args()
    translations = {}
    for locale in sorted((args.game / 'locales/translations/en-US').glob('*.json')):
        # 0.40's translations include // comments, like the JBeam sources.
        translations.update(decode_jbeam(locale.read_text(encoding='utf-8-sig')))
    def label(raw, fallback):
        if isinstance(raw, str): return translations.get(raw, raw if not raw.startswith(('vehiclesData.', 'ui.')) else fallback)
        if isinstance(raw, dict):
            text = label(raw.get('txt', ''), fallback)
            for key, val in raw.get('ctx', {}).items():
                replacement = label(val, val)
                text = re.sub(r'\{\{\s*'+re.escape(key)+r'\s*\|\s*translate\s*\}\}',lambda m:replacement,text)
                text = text.replace('{'+key+'}', replacement)
            return text
        return fallback
    wheels, auxiliaries, vehicles, definitions = {}, set(), {}, []
    for archive in sorted((args.game/'content/vehicles').glob('*.zip')):
        with ZipFile(archive) as z:
            for path in z.namelist():
                if re.fullmatch(r'vehicles/[^/]+/info.json', path):
                    info = decode_jbeam(z.read(path).decode('utf-8-sig'))
                    model = path.split('/')[1]
                    vehicles[model] = {'id':model, 'name':label(info.get('Name'), model), 'brand':info.get('Brand', ''), 'config':info.get('default_pc')}
                if not path.endswith('.jbeam'): continue
                text = z.read(path).decode('utf-8-sig')
                if not re.search(r'\[\s*"steering"\s*,', text): continue
                try: parts = decode_jbeam(text)
                except Exception as exc: raise ValueError(f'{archive.name}:{path}: {exc}') from exc
                for part_id, part in parts.items():
                    if not isinstance(part, dict): continue
                    rows = [row for row in part.get('props', []) if isinstance(row, list) and len(row)>1 and row[0]=='steering' and isinstance(row[1], str)]
                    candidates = []
                    for row in rows:
                        mesh = row[1]
                        if AUXILIARY.search(mesh): auxiliaries.add(mesh)
                        else: candidates.append(mesh)
                    if not candidates: continue
                    # A split wheel is identified by its gripping rim (normal/cut).
                    mesh = sorted(candidates, key=lambda m:('_rim' not in m, m))[0]
                    model = path.split('/')[1]
                    if model == 'common': model = path.split('/')[2] if len(path.split('/'))>3 else part.get('slotType','').split('_')[0]
                    name = label(part.get('information',{}).get('name'), mesh)
                    definitions.append({'key':mesh, 'part':part_id, 'slot':part.get('slotType'), 'vehicle':model, 'name':name})
                    entry = wheels.setdefault(mesh, {'key':mesh,'name':name,'vehicles':set(),'parts':[]})
                    entry['vehicles'].add(model)
                    entry['parts'].append({'id':part_id,'vehicle':model,'name':name})
    # Models loading a common part are found from the actual slot definitions.
    for model in ('pickup','roamer','van','md_series'):
        archive = args.game/'content/vehicles'/f'{model}.zip'
        if not archive.exists(): continue
        with ZipFile(archive) as z:
            slots = set()
            for path in z.namelist():
                if path.endswith('.jbeam'): slots.update(re.findall(r'\[\s*"([^"]*steer[^"]*)"\s*,', z.read(path).decode('utf-8-sig')))
        for definition in definitions:
            if definition['slot'] in slots: wheels[definition['key']]['vehicles'].add(model)
    for entry in wheels.values(): entry['vehicles'] = sorted(entry['vehicles'])
    payload = {'schema':1, 'source':'Installed official BeamNG vehicle JBeam definitions', 'wheels':sorted(wheels.values(),key=lambda w:w['key']), 'auxiliaryMeshes':sorted(auxiliaries - wheels.keys()), 'vehicles':sorted(vehicles.values(),key=lambda v:v['id'])}
    (ROOT/'mod/hotw/wheelCatalog.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
    regular = [w for w in payload['wheels'] if w['vehicles']!=['simple_traffic']]
    traffic = [w for w in payload['wheels'] if w['vehicles']==['simple_traffic']]
    lines = ['# Lista de volantes oficiais', '', f'{len(regular)} perfis de volante nos veículos completos do jogo. Gerada dos JBeams instalados. Perfis são compartilhados pela malha; variantes de acabamento/paddles com a mesma malha usam a mesma calibração. O menu Debug indica se o volante equipado tem ou não uma configuração salva.', '', '| Malha / perfil | Nome | Veículos |', '| --- | --- | --- |']
    for entry in regular: lines.append(f"| `{entry['key']}` | {entry['name'].replace('|', '/')} | {', '.join(entry['vehicles'])} |")
    lines += ['', '## Modelos simplificados de tráfego', '', f'{len(traffic)} malhas adicionais, usadas pelos veículos simplificados de tráfego:', '', '| Malha / perfil | Nome |', '| --- | --- |']
    for entry in traffic: lines.append(f"| `{entry['key']}` | {entry['name'].replace('|', '/')} |")
    (ROOT/'docs/VOLANTES.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print(f"Catalog: {len(wheels)} wheel profiles, {len(definitions)} parts, {len(auxiliaries - wheels.keys())} auxiliary meshes.")

if __name__ == '__main__': main()
