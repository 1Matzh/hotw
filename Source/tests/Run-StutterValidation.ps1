# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
param([string]$Label='before')
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$userRoot='G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'
$evidence=Join-Path $root ('Source/experiments/stutter-2026-11/'+$Label)
New-Item -ItemType Directory -Path $evidence -Force | Out-Null
if(Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue){throw 'Close BeamNG before validation.'}
$installed=Join-Path $userRoot 'mods/gameplay/hotw-0.4.1.zip'
$original=[IO.File]::ReadAllBytes($installed)
$snapshot=@{}
foreach($relative in @('settings/settings.json','settings/game-settings.json','settings/hotw/wheels.json','settings/hotw/body.json','settings/hotw/hands.json','settings/hotw/feet.json','settings/hotw/interface.json','settings/hotw/pedals.json','settings/hotw/character.json','settings/hotw/sizes.json')){
 $path=Join-Path $userRoot $relative;$snapshot[$path]=if(Test-Path -LiteralPath $path){[IO.File]::ReadAllBytes($path)}else{$null}
}
$game=$null;$started=Get-Date
try{
 Copy-Item -LiteralPath (Join-Path $root 'Dist/hotw-stutter-test.zip') -Destination $installed -Force
 $game=Start-Process -FilePath 'G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe' -WorkingDirectory 'G:/SteamLibrary/steamapps/common/BeamNG.drive' -WindowStyle Hidden -PassThru
 $reportPath=Join-Path $userRoot 'settings/hotw_stutter_result.json'
 while(-not $game.HasExited -and ((Get-Date)-$started).TotalSeconds -lt 330){
  if((Test-Path -LiteralPath $reportPath)-and(Get-Item -LiteralPath $reportPath).LastWriteTime -gt $started){
   $report=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
   if($report.finished){Copy-Item -LiteralPath $reportPath -Destination (Join-Path $evidence 'result.json');Write-Output "Finished: $Label error=$($report.error)";break}
  }
  Start-Sleep -Seconds 2
 }
 Copy-Item -LiteralPath (Join-Path $userRoot 'beamng.log') -Destination (Join-Path $evidence 'beamng.log')
 Get-ChildItem -LiteralPath (Join-Path $userRoot 'temp/hotw/vehicle-inspection') -Filter '*.cdae' -ErrorAction SilentlyContinue | Where-Object Name -NotLike '*_source*' | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $evidence }
 Get-ChildItem -LiteralPath (Join-Path $userRoot 'settings') -Filter 'hotw_stutter_*.png' | ForEach-Object {Copy-Item -LiteralPath $_.FullName -Destination $evidence}
 if(-not(Test-Path -LiteralPath (Join-Path $evidence 'result.json'))){throw 'No fresh completed native report.'}
}finally{
 if($game-and-not $game.HasExited){Stop-Process -Id $game.Id -Force;$game.WaitForExit()}
 [IO.File]::WriteAllBytes($installed,$original)
 foreach($path in $snapshot.Keys){if($null-ne $snapshot[$path]){[IO.File]::WriteAllBytes($path,$snapshot[$path])}elseif(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path}}
}
