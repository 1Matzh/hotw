# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$userRoot=(Resolve-Path -LiteralPath 'G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current').Path
if (Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue) { throw 'Close the game before validation.' }
$reportPath=Join-Path $userRoot 'settings/hotw_calibration_test.json'
$started=Get-Date
$gameProcess=$null
$report=$null
$originalFiles=@{}
foreach ($relative in @('settings/settings.json','settings/game-settings.json','settings/postfxSettings.postfx','settings/hotw/wheels.json','settings/hotw/interface.json')) {
  $path=Join-Path $userRoot $relative
  $originalFiles[$path]=if(Test-Path -LiteralPath $path){[IO.File]::ReadAllBytes($path)}else{$null}
}
try {
  & "$root/Source/tools/Install.ps1" -UserFolder $userRoot -ArchiveName 'handsonthewheel-beta-test.zip'
  $gameProcess=Start-Process -FilePath 'G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe' -WorkingDirectory 'G:/SteamLibrary/steamapps/common/BeamNG.drive' -WindowStyle Hidden -PassThru
  Write-Output "Beta validation PID $($gameProcess.Id)"
  while (((Get-Date)-$started).TotalSeconds -lt 240 -and -not $gameProcess.HasExited) {
    Start-Sleep -Seconds 3
    if ((Test-Path -LiteralPath $reportPath) -and (Get-Item -LiteralPath $reportPath).LastWriteTime -gt $started) {
      $report=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
      if ($report.finished) { break }
    }
  }
} finally {
  if ($gameProcess -and -not $gameProcess.HasExited) { Stop-Process -Id $gameProcess.Id -Force; $gameProcess.WaitForExit() }
  for ($attempt=0; $attempt -lt 30; $attempt++) {
    if (-not (Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue)) { break }
    Start-Sleep -Seconds 1
  }
  foreach ($path in $originalFiles.Keys) {
    if (-not $path.StartsWith($userRoot+[IO.Path]::DirectorySeparatorChar)) { throw 'Unexpected settings restore path.' }
    if ($null -ne $originalFiles[$path]) { [IO.File]::WriteAllBytes($path,$originalFiles[$path]) }
    elseif (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
  }
  & "$root/Source/tools/Install.ps1" -UserFolder $userRoot
  Write-Output 'Restored user settings and normal package.'
}
if (-not $report.finished) { throw 'Beta validation timed out.' }
if ($report.error -or -not $report.uiInteraction.success) { throw ($report | ConvertTo-Json -Depth 5) }
Write-Output ($report.uiInteraction | ConvertTo-Json -Depth 5)
