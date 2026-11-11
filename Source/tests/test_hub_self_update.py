# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Exercise verified app downloads, executable swaps, rollback, and restart."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.request import Request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/hub'))
import app
import updater

payload = b'verified replacement executable'
digest = hashlib.sha256(payload).hexdigest()
name = 'HOTW-Hub.exe' if sys.platform == 'win32' else 'HOTW-Hub-linux-x86_64'
base = updater.REPOSITORY + '/releases/download/v0.1.1/'
release = {'tag_name': 'v0.1.1', 'assets': [
    {'name': name, 'size': len(payload), 'state': 'uploaded', 'browser_download_url': base + name, 'digest': 'sha256:' + digest},
    {'name': 'SHA256SUMS.txt', 'state': 'uploaded', 'browser_download_url': base + 'SHA256SUMS.txt'}]}


def response(request, **options):
    if request.full_url == updater.RELEASE_API:
        return BytesIO(json.dumps(release).encode())
    if request.full_url == base + 'SHA256SUMS.txt':
        return BytesIO((digest + '  ' + name + '\n').encode())
    if request.full_url == base + name:
        return BytesIO(payload)
    raise AssertionError(request.full_url)


with patch.object(updater, 'build_opener', return_value=SimpleNamespace(open=response)):
    available = updater.latest_release('0.1.0')
    assert available['tag'] == 'v0.1.1'
    assert updater.latest_release('0.1.1') is None
    release['prerelease'] = True
    assert updater.latest_release('0.1.0') is None
    release['prerelease'] = False
    release['assets'][0]['browser_download_url'] = 'https://example.com/app.exe'
    assert updater.latest_release('0.1.0') is None
    release['assets'][0]['browser_download_url'] = base + name

    with TemporaryDirectory() as temporary:
        root = Path(temporary).resolve()
        target = root / 'My Hub.exe'
        target.write_bytes(b'original executable')
        progress = []
        job = updater.prepare_update(available, target, progress.append)
        assert sum(progress) == len(payload)
        assert target.read_bytes() == b'original executable'
        assert updater.read_job(job)[1] == target
        with patch.object(updater, 'wait_for_exit'), patch.object(updater.time, 'sleep'), \
                patch.object(updater, 'launch', return_value=SimpleNamespace(poll=lambda: None)) as launch:
            assert updater.apply_update(job) == 0
            assert target.read_bytes() == payload
            assert (job.parent / 'previous').read_bytes() == b'original executable'
            assert launch.call_args.args[0][:2] == [target, '--finish-update']
            updater.cleanup_update(job, 123)
            assert not job.parent.exists()

        available['digest'] = 'sha256:' + '0' * 64
        try:
            updater.prepare_update(available, target, progress.append)
        except updater.CatalogError:
            pass
        else:
            raise AssertionError('A mismatched release digest was accepted')
        assert not list(root.glob(updater.UPDATE_PREFIX + '*'))
        available['digest'] = 'sha256:' + digest

        def interrupted(request, **options):
            if request.full_url == available['url']:
                return BytesIO(payload[:-1])
            return response(request, **options)

        with patch.object(updater, 'build_opener', return_value=SimpleNamespace(open=interrupted)):
            try:
                updater.prepare_update(available, target, progress.append)
            except updater.CatalogError:
                pass
            else:
                raise AssertionError('An incomplete update was accepted')
        assert not list(root.glob(updater.UPDATE_PREFIX + '*'))

        job = updater.prepare_update(available, target, progress.append)
        with patch.object(updater, 'launch', side_effect=OSError('Worker failed to start')):
            try:
                updater.start_update(job)
            except OSError:
                pass
            else:
                raise AssertionError('A failed worker launch was reported as successful')
        assert not job.parent.exists()
        assert target.read_bytes() == payload

        for failure in ('promote', 'launch'):
            target.write_bytes(b'original executable')
            job = updater.prepare_update(available, target, progress.append)
            replace = updater.os.replace

            def replace_file(source, destination):
                if failure == 'promote' and source.name == 'incoming':
                    raise OSError('Simulated failed promotion')
                return replace(source, destination)

            launcher = Mock(return_value=SimpleNamespace(poll=lambda: None))
            if failure == 'launch':
                launcher.side_effect = [OSError('Simulated failed launch'), SimpleNamespace()]
            with patch.object(updater, 'wait_for_exit'), patch.object(updater.time, 'sleep'), \
                    patch.object(updater.os, 'replace', side_effect=replace_file), \
                    patch.object(updater, 'launch', launcher):
                assert updater.apply_update(job) == 1
                assert target.read_bytes() == b'original executable'
                assert '--update-error' in launcher.call_args.args[0]
                updater.cleanup_update(job, 123)

        job = updater.prepare_update(available, target, progress.append)
        details = json.loads(job.read_text())
        details['target'] = str(root.parent / 'outside.exe')
        job.write_text(json.dumps(details))
        try:
            updater.read_job(job)
        except updater.CatalogError:
            pass
        else:
            raise AssertionError('An update outside its executable folder was accepted')
        details['target'] = str(target)
        job.write_text(json.dumps(details))

        hub = app.Hub()
        hub._release = available
        hub._window = SimpleNamespace(destroy=Mock())
        with patch.object(sys, 'frozen', True, create=True), patch.object(sys, 'executable', str(target)), \
                patch.object(app, 'prepare_update', return_value=job), patch.object(app, 'start_update') as start:
            hub.update_app()
            start.assert_called_once_with(job)
            hub._window.destroy.assert_called_once()
            assert hub._handoff and hub.can_close() and hub.download_progress() is None

redirects = updater.ReleaseRedirects()
for url in ('http://github.com/file', 'https://example.com/file'):
    try:
        redirects.redirect_request(Request(base + name), None, 302, 'Found', {}, url)
    except updater.CatalogError:
        pass
    else:
        raise AssertionError('An untrusted redirect was accepted')

with patch.object(updater.sys, 'platform', 'linux'), patch.object(updater.subprocess, 'Popen') as spawn:
    updater.launch(['/tmp/HOTW Hub', '--apply-update', '/tmp/job.json'])
    assert spawn.call_args.kwargs['start_new_session']
    assert spawn.call_args.kwargs['env']['PYINSTALLER_RESET_ENVIRONMENT'] == '1'
    with patch.object(updater.os, 'kill', side_effect=ProcessLookupError):
        updater.wait_for_exit(123)

print('PASS: release selection, checksums, portable replacement, rollback, restart handoff and path boundaries')
