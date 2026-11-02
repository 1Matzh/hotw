# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$userRoot='G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'
$reportPath=Join-Path $userRoot 'settings/hotw_bug_validation.json'
$started=Get-Date
$gameProcess=$null
$report=$null
try {
  & "$root/Source/tools/Install.ps1" -UserFolder $userRoot -ArchiveName 'handsonthewheel-bug-test.zip'
  $gameProcess=Start-Process -FilePath 'G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe' -WorkingDirectory 'G:/SteamLibrary/steamapps/common/BeamNG.drive' -WindowStyle Hidden -PassThru
  Write-Output "Bug-validation PID $($gameProcess.Id)"
  while (((Get-Date)-$started).TotalSeconds -lt 180 -and -not $gameProcess.HasExited) {
    Start-Sleep -Seconds 3
    if ((Test-Path -LiteralPath $reportPath) -and (Get-Item -LiteralPath $reportPath).LastWriteTime -gt $started) {
      $report=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json -AsHashtable
      if ($report.finished) {
        if ($report.error) { throw "Game regression failed: $($report.error)" }
        Write-Output 'PASS: native wheel cameras, original camera restore, right thumb debug, walking/reentry and external visibility.'
        break
      }
    }
  }
  if (-not $report -or -not $report.finished) { throw 'Game regression did not finish.' }
} finally {
  if ($gameProcess -and -not $gameProcess.HasExited) { Stop-Process -Id $gameProcess.Id -Force; $gameProcess.WaitForExit() }
  for ($attempt=0; $attempt -lt 20; $attempt++) {
    if (-not (Get-Process -Name 'BeamNG.drive.x64' -ErrorAction SilentlyContinue)) { break }
    Start-Sleep -Seconds 1
  }
  & "$root/Source/tools/Install.ps1" -UserFolder $userRoot
  Write-Output 'Restored normal package.'
}
