# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Export the unpacked community catalog from the existing authoring assets."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


def write_json(path, data):
    path.write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode())


def export(destination):
    source = Path(__file__).resolve().parents[1]
    mod = source / 'mod'
    layout = json.loads((source / 'package-layout.json').read_bytes())
    overrides = layout['overrides']
    colors = overrides['hotw/characterColors.json']['content']['characters']
    catalog = json.loads((mod / 'hotw/characters.json').read_bytes())
    destination.mkdir(parents=True, exist_ok=True)
    previous_path = destination / 'catalog.json'
    previous = {entry['id']: entry for entry in json.loads(previous_path.read_bytes())['characters']} if previous_path.exists() else {}
    now = datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')
    listing = []
    for character in catalog['characters']:
        character_id = character['id']
        if character_id == 'default':
            continue
        directory = destination / 'characters' / character_id
        directory.mkdir(parents=True, exist_ok=True)
        credit_key='authors'if 'authors'in character else'author'
        metadata = {key: character[key] for key in ('id', 'name', credit_key)}
        write_json(directory / 'character.json', metadata)
        write_json(directory / 'colors.json', colors.get(character_id, []))
        for field, filename in (('model', 'fullbody.xml'), ('meshes', 'fullbody.json'),
                                ('feet', 'feet.json'), ('materials', 'materials.json'),
                                ('thumbnail', 'thumbnail.png')):
            path = character[field].lstrip('/')
            content = (mod / path).read_bytes()
            if field == 'model':
                assert b'name="bounds"' in content, 'Author seated culling bounds before publishing: '+character_id
            if path in overrides:
                assert hashlib.sha256(content).hexdigest() == overrides[path]['sourceHash'], path
                write_json(directory / filename, overrides[path]['content'])
            else:
                (directory / filename).write_bytes(content)
        texture_root = mod / 'hotw/characters' / character_id
        files = {p.relative_to(directory).as_posix(): p for p in directory.iterdir() if p.is_file()}
        for asset in sorted(texture_root.rglob('*')):
            if asset.suffix in {'.dds', '.png'} and asset.relative_to(mod).as_posix() not in layout['excluded']:
                relative = asset.relative_to(texture_root)
                output = directory / relative
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_bytes(asset.read_bytes())
                files[relative.as_posix()] = output
        listing.append(dict(metadata, files=[
            {'path': name, 'size': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
            for name, path in sorted(files.items())
        ]))
    for entry in listing:
        old = previous.get(entry['id'], {})
        entry['createdAt'] = old.get('createdAt', now)
        entry['updatedAt'] = old.get('updatedAt', entry['createdAt']) if old.get('files') == entry['files'] else now
    write_json(destination / 'catalog.json', {'schema': 1, 'characters': listing})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    export(parser.parse_args().destination)
