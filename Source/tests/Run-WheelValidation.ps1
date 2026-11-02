# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
param([string]$UserFolder='G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current')
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$reportPath=Join-Path $UserFolder 'settings/hotw_wheel_validation.json'
$started=Get-Date
$gameProcess=$null
$report=$null
$profilePath=Join-Path $UserFolder 'settings/hotw/wheels.json'
$profileHash=(Get-FileHash -LiteralPath $profilePath).Hash
try {
  & "$root/Source/tools/Install.ps1" -UserFolder $UserFolder -ArchiveName 'handsonthewheel-wheel-test.zip'
  $gameProcess=Start-Process -FilePath 'G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe' -WorkingDirectory 'G:/SteamLibrary/steamapps/common/BeamNG.drive' -WindowStyle Hidden -PassThru
  Write-Output "Wheel validation PID $($gameProcess.Id)"
  while (((Get-Date)-$started).TotalSeconds -lt 650 -and -not $gameProcess.HasExited) {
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
  & "$root/Source/tools/Install.ps1" -UserFolder $UserFolder
}
if ((Get-FileHash -LiteralPath $profilePath).Hash -ne $profileHash) { throw 'Saved wheel profiles changed during validation.' }
if (-not $report -or -not $report.finished -or -not $report.success) { throw "Wheel validation failed: $($report.error)" }
New-Item -ItemType Directory -Path "$root/Source/references/wheel-validation" -Force | Out-Null
Copy-Item -LiteralPath $reportPath -Destination "$root/Source/references/wheel-validation/report.json"
Write-Output "PASS: $($report.cases.Count) native wheel setups; saved profiles unchanged."
