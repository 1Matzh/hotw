# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Exercise ZIP-name migration using an isolated copy of the real installer."""
from pathlib import Path
import json
import os
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
metadata = Path('Source/mod/mod_info/handsonthewheel/info.json')
release_info = (root / metadata).read_bytes()
release_name = f"hotw-{json.loads(release_info)['version']}.zip"
# Windows PowerShell must discover its own modules rather than inheriting the
# PowerShell 7 module paths from the development terminal.
environment = {key: value for key, value in os.environ.items() if key.lower() != 'psmodulepath'}
with tempfile.TemporaryDirectory(prefix='hotw-install-name-') as directory:
    sandbox = Path(directory).resolve()
    assert sandbox != root and sandbox.is_relative_to(Path(tempfile.gettempdir()).resolve())
    for scenario in ('fresh', 'legacy', 'both', 'current', 'versioned', 'duplicate'):
        project = sandbox / scenario
        tools = project / 'Source/tools'
        tools.mkdir(parents=True)
        installer = tools / 'Install.ps1'
        # This copy only installs dummy bytes into the fixture. Its behavior
        # must not depend on whether the user's real game is currently open.
        code=(root/'Source/tools/Install.ps1').read_text()
        guard="Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue"
        assert guard in code,'Production installer lost its running-game guard'
        installer.write_text(code.replace(guard,'$false',1))
        (project / metadata).parent.mkdir(parents=True)
        (project / metadata).write_bytes(release_info)
        dist = project / 'Dist'
        dist.mkdir()
        (dist / release_name).write_bytes(b'new-release')
        user = project / 'user'
        mods = user / 'mods'
        mods.mkdir(parents=True)
        settings = user / 'settings/hotw'
        settings.mkdir(parents=True)
        personal = settings / 'wheels.json'
        personal.write_bytes(b'personal-settings-preserved')
        previous = []
        if scenario in ('legacy', 'both'):
            (mods / 'handsonthewheels.zip').write_bytes(b'legacy-release')
            previous.append(b'legacy-release')
        if scenario in ('current', 'both'):
            (mods / 'handsonthewheel.zip').write_bytes(b'current-release')
            previous.append(b'current-release')
        if scenario in ('versioned', 'duplicate'):
            (mods / 'hotw-0.5.0.zip').write_bytes(b'versioned-release')
            previous.append(b'versioned-release')
        if scenario == 'duplicate':
            previous_release_name = 'hotw-1.0.0.zip' if release_name != 'hotw-1.0.0.zip' else 'hotw-0.3.0.zip'
            (mods / previous_release_name).write_bytes(b'old-versioned-release')
            previous.append(b'old-versioned-release')
        (mods / 'unrelated-mod.zip').write_bytes(b'other-mod-preserved')
        command = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(installer), '-UserFolder', str(user)]
        result = subprocess.run(command, capture_output=True, text=True, env=environment)
        assert result.returncode == 0, result.stderr
        assert (mods / release_name).read_bytes() == b'new-release'
        assert not (mods / 'hotw-0.5.0.zip').exists(), 'Previous release must not remain installed alongside the update'
        assert not (mods / 'handsonthewheel.zip').exists()
        if scenario == 'duplicate':
            assert not (mods / previous_release_name).exists()
        assert (mods / 'unrelated-mod.zip').read_bytes() == b'other-mod-preserved'
        assert not (mods / 'handsonthewheels.zip').exists(), 'Do not leave two copies installed'
        assert personal.read_bytes() == b'personal-settings-preserved'
        backups = project / 'Source/backups'
        assert sorted(path.read_bytes() for path in backups.glob('*.zip')) == sorted(previous)
        result = subprocess.run(command, capture_output=True, text=True, env=environment)
        assert result.returncode == 0, result.stderr
        assert len(list(backups.glob('*.zip'))) == len(previous), 'Reinstalling the same ZIP creates no extra backup'
print('PASS: fresh install, old ZIP migration, duplicate-name cleanup, backups, repeat install and player settings.')
