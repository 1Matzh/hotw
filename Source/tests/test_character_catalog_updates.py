# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Exercise catalog updates and removal of an unpublished installed character."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import hotw_character_catalog as catalog


def manifest(assets):
    files = [{'path': path, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
             for path, data in assets.items()]
    return catalog.parse_catalog(json.dumps({'schema': 1, 'characters': [
        {'id': 'test', 'name': 'Test', 'author': 'Test', 'files': files}
    ]}))


with TemporaryDirectory() as work:
    user = Path(work).resolve()
    (user / 'settings').mkdir()
    library = catalog.Library(user)
    assets = dict.fromkeys(catalog.REQUIRED, b'initial bytes')
    with patch.object(catalog, 'fetch', side_effect=lambda path, size: assets[path.split('/', 2)[2]]), \
            patch.object(catalog, 'verify_assets'):
        library.catalog = manifest(assets)
        library.install('test')
        folder = library.characters / 'test'
        marker = folder / catalog.MARKER
        old_marker = json.loads(marker.read_bytes())
        del old_marker['revision']
        marker.write_text(json.dumps(old_marker), encoding='utf-8')
        assert not library.update_available(library.entry('test'))

        assets['fullbody.xml'] = b'updated bytes'
        library.catalog = manifest(assets)
        assert library.update_available(library.entry('test'))
        rename = catalog.os.rename

        def fail_swap(source, destination):
            if source.parent != library.recovery and source.parent.name.startswith('character-'):
                raise OSError('Simulated failed rename')
            return rename(source, destination)

        with patch.object(catalog.os, 'rename', side_effect=fail_swap):
            try:
                library.install('test', update=True)
            except OSError:
                assert (folder / 'fullbody.xml').read_bytes() == b'initial bytes'
            else:
                raise AssertionError('A failed swap was reported as successful')

        library.install('test', update=True)
        assert (folder / 'fullbody.xml').read_bytes() == assets['fullbody.xml']
        assert not library.update_available(library.entry('test'))

        # Simulate shutdown between moving the old copy aside and promoting the new one.
        rename(folder, library.recovery / 'test')
        library = catalog.Library(user)
        assert (folder / 'fullbody.xml').read_bytes() == assets['fullbody.xml']
        library.catalog = {}
        library.uninstall('test')
        assert not folder.exists()

print('PASS: legacy manifests, same-ID update, failed-swap rollback, crash recovery and offline removal')
