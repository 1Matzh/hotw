# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Verify remembered profiles and recovery without modifying a real BeamNG folder."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/hub'))
import app as hub


with TemporaryDirectory() as temporary:
    root = Path(temporary).resolve()
    profile = root / 'BeamNG João/current'
    (profile / 'settings').mkdir(parents=True)
    preferences = root / 'preferences/settings.json'
    environment = {'LOCALAPPDATA': str(root / 'local'), 'XDG_DATA_HOME': str(root / 'data')}
    webview = SimpleNamespace(FileDialog=SimpleNamespace(FOLDER='folder'))
    with patch.object(hub, 'preferences_path', return_value=preferences), \
            patch.dict(os.environ, environment), patch.object(sys, 'frozen', False, create=True), \
            patch.dict(sys.modules, {'webview': webview}):
        first = hub.Hub()
        assert first.initialize()['profile'] is None
        first._window = SimpleNamespace(create_file_dialog=lambda kind: [str(profile)])
        assert first.choose_profile()['profile'] == str(profile)
        assert json.loads(preferences.read_text()) == {'profile': str(profile)}
        assert not list(preferences.parent.glob('settings-*.tmp'))

        restarted = hub.Hub()
        assert restarted.initialize()['profile'] == str(profile)
        assert restarted._library.characters == profile / 'hotw/characters'

        restarted._window = SimpleNamespace(create_file_dialog=lambda kind: None)
        saved = preferences.read_bytes()
        assert restarted.choose_profile() is None
        assert preferences.read_bytes() == saved

        restarted._window = SimpleNamespace(create_file_dialog=lambda kind: [str(root)])
        try:
            restarted.choose_profile()
        except hub.CatalogError:
            pass
        else:
            raise AssertionError('A folder without settings was accepted')
        assert restarted._snapshot()['profile'] == str(profile)
        assert preferences.read_bytes() == saved

        other = root / 'other/current'
        (other / 'settings').mkdir(parents=True)
        restarted._window = SimpleNamespace(create_file_dialog=lambda kind: [str(other)])
        with patch.object(hub.os, 'replace', side_effect=PermissionError('read-only preferences')):
            result = restarted.choose_profile()
        assert result['error'] and result['profile'] == str(profile)
        assert preferences.read_bytes() == saved
        assert not list(preferences.parent.glob('settings-*.tmp'))

        preferences.write_text(json.dumps({'profile': str(root / 'missing')}))
        assert hub.Hub().initialize()['profile'] is None
        with patch.object(sys, 'frozen', True), \
                patch.object(sys, 'executable', str(profile / 'hotw/HOTW-Hub.exe')):
            assert hub.Hub().initialize()['profile'] == str(profile)
            assert hub.Hub().initialize()['installed'] == []
        with patch.object(sys, 'frozen', True), \
                patch.object(sys, 'executable', str(profile / 'hotw/characters/HOTW-Hub.exe')):
            assert hub.Hub().initialize()['profile'] == str(profile)

        preferences.write_text('{invalid JSON')
        assert hub.Hub().initialize()['profile'] is None

print('PASS: profile persistence, restart, cancelled/invalid selection, atomic save failure, missing folder and bundled launch')
