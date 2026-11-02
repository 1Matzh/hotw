# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$userRoot='G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'
$reportPath=Join-Path $userRoot 'settings/hotw_pose_validation.json'
$started=Get-Date
$gameProcess=$null
try {
  & "$root/Source/tools/Install.ps1" -UserFolder $userRoot -ArchiveName 'handsonthewheel-pose-test.zip'
  $gameProcess=Start-Process -FilePath 'G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe' -WorkingDirectory 'G:/SteamLibrary/steamapps/common/BeamNG.drive' -WindowStyle Hidden -PassThru
  Write-Output "Pose validation PID $($gameProcess.Id)"
  while (((Get-Date)-$started).TotalSeconds -lt 420 -and -not $gameProcess.HasExited) {
    Start-Sleep -Seconds 3
    if ((Test-Path -LiteralPath $reportPath) -and (Get-Item -LiteralPath $reportPath).LastWriteTime -gt $started) {
      $report=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
      if ($report.finished) { Write-Output "Test finished: $($report.error)"; break }
    }
  }
} finally {
  if ($gameProcess -and -not $gameProcess.HasExited) { Stop-Process -Id $gameProcess.Id -Force; $gameProcess.WaitForExit() }
  for ($attempt=0; $attempt -lt 20; $attempt++) {
    if (-not (Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue)) { break }
    Start-Sleep -Seconds 1
  }
  & "$root/Source/tools/Install.ps1" -UserFolder $userRoot
  Write-Output 'Restored normal package; no automatic test installed.'
}
if (-not $report -or -not $report.finished -or -not $report.success) { throw 'Pose validation did not pass; inspect the report/log.' }
