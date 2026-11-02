# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$userRoot='G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'
$gameRoot='G:/SteamLibrary/steamapps/common/BeamNG.drive'
$evidence=Join-Path $root 'Source/experiments/hdr-0.4.1'
New-Item -ItemType Directory -Path $evidence -Force | Out-Null
if(Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue){throw 'Close BeamNG before HDR output diagnosis.'}
$probe=Join-Path $userRoot 'mods/hotw-hdr-probe.zip'
if(Test-Path -LiteralPath $probe){throw 'A probe already exists; do not overwrite it.'}
$backups=@{}
foreach($relative in @('settings/settings.json','settings/cloud/graphic.json','settings/hotw/interface.json')){
 $path=Join-Path $userRoot $relative
 $backups[$path]=if(Test-Path -LiteralPath $path){[IO.File]::ReadAllBytes($path)}else{$null}
}
$game=$null
try{
 Copy-Item -LiteralPath (Join-Path $root 'Dist/hotw-hdr-probe.zip') -Destination $probe
 foreach($api in @('d3d12','vk')){
  $started=Get-Date
  # HDR capability depends on the active screen; use a real visible game window.
  $game=Start-Process -FilePath "$gameRoot/Bin64/BeamNG.drive.x64.exe" -WorkingDirectory $gameRoot -ArgumentList @('-gfx',$api,'-dont-grab-window-focus') -WindowStyle Normal -PassThru
  Write-Output "Reading native HDR output via $api (PID $($game.Id))."
  while(-not $game.HasExited -and ((Get-Date)-$started).TotalSeconds -lt 120){Start-Sleep -Seconds 2}
  if(-not $game.HasExited){Stop-Process -Id $game.Id -Force;$game.WaitForExit();throw "HDR probe timed out: $api"}
  $report=Join-Path $userRoot 'settings/hotw_hdr_probe_result.json'
  if(-not (Test-Path -LiteralPath $report) -or (Get-Item -LiteralPath $report).LastWriteTime -lt $started){throw "No fresh native HDR report for $api"}
  Copy-Item -LiteralPath $report -Destination "$evidence/$api.json"
  Copy-Item -LiteralPath "$userRoot/beamng.log" -Destination "$evidence/$api.log"
  Get-Content -LiteralPath $report -Raw
 }
}finally{
 if($game -and -not $game.HasExited){Stop-Process -Id $game.Id -Force;$game.WaitForExit()}
 foreach($path in $backups.Keys){if($null-ne $backups[$path]){[IO.File]::WriteAllBytes($path,$backups[$path])}elseif(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path}}
 if(Test-Path -LiteralPath $probe){Remove-Item -LiteralPath $probe}
 Write-Output 'Temporary probe removed; graphics and HOTW preferences restored.'
}
