# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
param([switch]$InteriorOnly,[switch]$ReplayOnly,[switch]$PedalsOnly,[switch]$ModsOnly,[switch]$TroubleMods,[switch]$FeetOnly,[switch]$CharactersOnly)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$userRoot=(Resolve-Path -LiteralPath 'G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current').Path
if (Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue) { throw 'Close the game before validation.' }
$reportPath=Join-Path $userRoot 'settings/hotw_full_body_test.json'
$requestPath=Join-Path $userRoot 'settings/hotw_full_body_test_request.json'
$evidence=Join-Path $root ('Source/experiments/fullbody-test-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $evidence -Force | Out-Null
$started=Get-Date
$gameProcess=$null
$report=$null
$stableArchive='hotw-0.4.1.zip'
$originalFiles=@{}
foreach ($relative in @('settings/settings.json','settings/game-settings.json','settings/postfxSettings.postfx','settings/hotw/wheels.json','settings/hotw/interface.json','settings/hotw/pedals.json','settings/hotw/character.json')) {
  $path=Join-Path $userRoot $relative
  $originalFiles[$path]=if(Test-Path -LiteralPath $path){[IO.File]::ReadAllBytes($path)}else{$null}
}
try {
  & "$root/Source/tools/Install.ps1" -UserFolder $userRoot -ArchiveName 'handsonthewheel-full-body-test.zip'
  @{expires=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()+600;interiorOnly=[bool]$InteriorOnly;replayOnly=[bool]$ReplayOnly;pedalsOnly=[bool]$PedalsOnly;modsOnly=[bool]$ModsOnly;troubleMods=[bool]$TroubleMods;feetOnly=[bool]$FeetOnly;charactersOnly=[bool]$CharactersOnly} | ConvertTo-Json | Set-Content -LiteralPath $requestPath -Encoding ASCII
  $gameProcess=Start-Process -FilePath 'G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe' -WorkingDirectory 'G:/SteamLibrary/steamapps/common/BeamNG.drive' -WindowStyle Hidden -PassThru
  Write-Output "Full body validation PID $($gameProcess.Id)"
  while (((Get-Date)-$started).TotalSeconds -lt 600 -and -not $gameProcess.HasExited) {
    Start-Sleep -Seconds 3
    if ((Test-Path -LiteralPath $reportPath) -and (Get-Item -LiteralPath $reportPath).LastWriteTime -gt $started) {
      try { $report=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json }
      catch { continue } # The game may still be writing this checkpoint.
      if ($report.finished) { break }
    }
  }
} finally {
  if(Test-Path -LiteralPath $requestPath) { Remove-Item -LiteralPath $requestPath }
  foreach($relative in @('beamng.log','settings/hotw_full_body_test.json')) {
    $path=Join-Path $userRoot $relative
    if(Test-Path -LiteralPath $path) { Copy-Item -LiteralPath $path -Destination $evidence }
  }
  if ($gameProcess -and -not $gameProcess.HasExited) {
    $null=$gameProcess.CloseMainWindow()
    if (-not $gameProcess.WaitForExit(15000)) { Stop-Process -Id $gameProcess.Id -Force; $gameProcess.WaitForExit() }
  }
  for ($attempt=0; $attempt -lt 30; $attempt++) {
    if (-not (Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue)) { break }
    Start-Sleep -Seconds 1
  }
  foreach ($path in $originalFiles.Keys) {
    if (-not $path.StartsWith($userRoot+[IO.Path]::DirectorySeparatorChar)) { throw 'Unexpected settings restore path.' }
    if ($null -ne $originalFiles[$path]) { [IO.File]::WriteAllBytes($path,$originalFiles[$path]) }
    elseif (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
  }
  & "$root/Source/tools/Install.ps1" -UserFolder $userRoot -ArchiveName $stableArchive
  foreach($name in @('legs_retracted_side','legs_retracted_front','feet_disabled','feet_editor','feet_saved','feet_unknown','interior','external','displaced','steering','bastion','moving','braking','impact','native_pose_mismatch','elbow_wide_bus','elbow_narrow_bus','look_down','neck_external','replay_live','replay_playback','pedals_throttle','pedals_brake','pedals_return','pedals_reset','etkc_throttle','etkc_brake','clutch_1','clutch_2','clutch_3')) {
    $path=Join-Path $userRoot "settings/hotw_fullbody_$name.png"
    if((Test-Path -LiteralPath $path) -and (Get-Item -LiteralPath $path).LastWriteTime -gt $started) {
      Copy-Item -LiteralPath $path -Destination $evidence
      if($name -like 'legs_retracted_*') {
        if((Get-Item -LiteralPath $path).DirectoryName -ne (Join-Path $userRoot 'settings')) { throw 'Unexpected leg capture path.' }
        Remove-Item -LiteralPath $path
      }
    }
  }
}
if (-not $report.finished -or -not $report.success) { throw ($report | ConvertTo-Json -Depth 6) }
Write-Output ($report | ConvertTo-Json -Depth 6)
