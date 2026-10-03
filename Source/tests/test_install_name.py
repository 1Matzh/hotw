"""Exercise ZIP-name migration using an isolated copy of the real installer."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
# Windows PowerShell must discover its own modules rather than inheriting the
# PowerShell 7 module paths from the development terminal.
environment = {key: value for key, value in os.environ.items() if key.lower() != 'psmodulepath'}
with tempfile.TemporaryDirectory(prefix='hotw-install-name-') as directory:
    sandbox = Path(directory).resolve()
    assert sandbox != root and sandbox.is_relative_to(Path(tempfile.gettempdir()).resolve())
    for scenario in ('fresh', 'legacy', 'both', 'current'):
        project = sandbox / scenario
        tools = project / 'Source/tools'
        tools.mkdir(parents=True)
        installer = tools / 'Install.ps1'
        shutil.copyfile(root / 'Source/tools/Install.ps1', installer)
        dist = project / 'Dist'
        dist.mkdir()
        (dist / 'handsonthewheel.zip').write_bytes(b'new-release')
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
        command = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(installer), '-UserFolder', str(user)]
        result = subprocess.run(command, capture_output=True, text=True, env=environment)
        assert result.returncode == 0, result.stderr
        assert (mods / 'handsonthewheel.zip').read_bytes() == b'new-release'
        assert not (mods / 'handsonthewheels.zip').exists(), 'Do not leave two copies installed'
        assert personal.read_bytes() == b'personal-settings-preserved'
        backups = project / 'Source/backups'
        assert sorted(path.read_bytes() for path in backups.glob('*.zip')) == sorted(previous)
        result = subprocess.run(command, capture_output=True, text=True, env=environment)
        assert result.returncode == 0, result.stderr
        assert len(list(backups.glob('*.zip'))) == len(previous), 'Reinstalling the same ZIP creates no extra backup'
print('PASS: fresh install, old ZIP migration, duplicate-name cleanup, backups, repeat install and player settings.')
