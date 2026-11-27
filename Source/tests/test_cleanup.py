# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Cleanup removes generated files, while sources, reports and final media survive."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

root=Path(__file__).resolve().parents[2]
environment={k:v for k,v in os.environ.items()if k.lower()!='psmodulepath'}
with tempfile.TemporaryDirectory(prefix='cleanup-check-',dir=root/'Source/experiments')as directory:
    project=Path(directory).resolve()
    assert project.is_relative_to((root/'Source/experiments').resolve()) and project!=root
    tools=project/'Source/tools';tools.mkdir(parents=True)
    shutil.copy2(root/'Source/tools/Clean.ps1',tools/'Clean.ps1')
    remove=['Dist/handsonthewheel-hand-anchor-test.zip','Dist/handsonthewheel-performance-test.zip',
            'Dist/hotw-0.4.0-video.zip','Source/backups/hotw-before-change.zip',
            'Source/experiments/run/frame.png','Source/experiments/run/beamng.log',
            'Source/references/screenshot.png']
    keep=['Dist/hotw-0.4.0.zip','Media/final-images.zip','Source/backups/hotw-0.4.0-release.zip',
          'Source/experiments/run/result.json','Source/experiments/ac_driver/arms_animated.blend',
          'Source/experiments/catalog/.git/HEAD','Source/experiments/catalog/characters/texture.png',
          'Source/experiments/worktree/.git','Source/experiments/worktree/characters/texture.png',
          'Source/assets/character.png','Source/mod/hotw/texture.png','Source/references/report.json']
    for name in remove+keep:
        p=project/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(name.encode())
    command=['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(tools/'Clean.ps1')]
    result=subprocess.run(command,capture_output=True,text=True,env=environment)
    assert result.returncode==0,result.stderr
    assert all((project/name).is_file()for name in remove+keep),'Preview deleted files'
    result=subprocess.run(command+['-Apply'],capture_output=True,text=True,env=environment)
    assert result.returncode==0,result.stderr
    assert all(not(project/name).exists()for name in remove),'Generated file survived'
    assert all((project/name).read_bytes()==name.encode()for name in keep),'Source/report/media/release was removed'
print('PASS: preview is read-only; cleanup removes generated files and keeps sources, reports, releases, final media and nested Git workspaces.')
