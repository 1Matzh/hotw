# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
param([int]$TimeoutSeconds=310,[switch]$Isolated,[switch]$HubWeb,[switch]$ManualHub,[switch]$LocalHubOnly,[switch]$OriginalDriver,[switch]$CameraCull)
$ErrorActionPreference='Stop'
if($CameraCull-and(-not $OriginalDriver-or $HubWeb-or $LocalHubOnly)){throw 'CameraCull requires OriginalDriver without Hub validation.'}
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$userRoot=(Resolve-Path 'G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current').Path
$evidence=Join-Path $root 'Source/experiments/horn-authoring'
if($LocalHubOnly){$evidence=Join-Path $root 'Source/experiments/hub-web'}
if($OriginalDriver){$evidence=Join-Path $root 'Source/experiments/original-driver-game'}
if($CameraCull){$evidence=Join-Path $root ('Source/experiments/driver-cull/'+(Get-Date -Format 'yyyyMMdd-HHmmss-fff'));if(Test-Path -LiteralPath $evidence){throw 'Camera cull evidence already exists.'}}
New-Item -ItemType Directory -Path $evidence -Force | Out-Null
$gameRoot='G:/SteamLibrary/steamapps/common/BeamNG.drive'
if(Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue){throw 'Close BeamNG before validation.'}
$testArchive=Join-Path $root 'Dist/hotw-horn-test.zip'
if($LocalHubOnly){$testArchive=Join-Path $root 'Dist/hotw-hub-test.zip'}
if($OriginalDriver){$testArchive=Join-Path $root 'Dist/hotw-original-driver-test.zip'}
if($CameraCull){$testArchive=Join-Path $root 'Dist/hotw-driver-cull-test.zip'}
$testHash=(Get-FileHash -LiteralPath $testArchive).Hash
$installed=Join-Path $userRoot 'mods/hotw-1.0.0.zip'
$packages=@{};$snapshot=@{};$game=$null;$hubTest=$null
foreach($relative in @('hotw/hub-preferences.json','settings/hotw_hand_anchor_request.json','settings/hotw_hub_test_request.json','settings/hotw_hub_session.json','settings/hotw_hub_test_done.json','mods/db.json','settings/settings.json','settings/game-settings.json','settings/hotw/wheels.json','settings/hotw/body.json','settings/hotw/hands.json','settings/hotw/feet.json','settings/hotw/interface.json','settings/hotw/pedals.json','settings/hotw/character.json','settings/hotw/passengers.json')){
 $path=Join-Path $userRoot $relative
 $snapshot[$path]=if(Test-Path -LiteralPath $path){[IO.File]::ReadAllBytes($path)}else{$null}
}
$started=Get-Date
try{
 if($Isolated){
  $databasePath=Join-Path $userRoot 'mods/db.json'
  $database=Get-Content -LiteralPath $databasePath -Raw | ConvertFrom-Json
  foreach($entry in $database.mods.PSObject.Properties){$entry.Value.active=($entry.Value.modID -eq 'HANDSONTHEWHEEL')}
  [IO.File]::WriteAllText($databasePath,($database | ConvertTo-Json -Depth 80),[Text.UTF8Encoding]::new($false))
 }
 foreach($relative in @('mods/hotw-1.0.0.zip','mods/gameplay/hotw-1.0.0.zip')){
  $path=[IO.Path]::GetFullPath((Join-Path $userRoot $relative))
  if(-not $path.StartsWith($userRoot+[IO.Path]::DirectorySeparatorChar)){throw 'Unexpected package path.'}
  if(Test-Path -LiteralPath $path){
   $name=if($relative.Contains('gameplay')){'native-before-gameplay.zip'}else{'native-before-root.zip'}
   $backup=[IO.Path]::GetFullPath((Join-Path $evidence $name))
   if(-not $backup.StartsWith([IO.Path]::GetFullPath($evidence)+[IO.Path]::DirectorySeparatorChar)){throw 'Unexpected snapshot path.'}
   if(Test-Path -LiteralPath $backup){throw 'Prior test snapshot exists; do not overwrite.'}
   Move-Item -LiteralPath $path -Destination $backup
   $packages[$path]=$backup
  }
 }
 [IO.File]::WriteAllText((Join-Path $userRoot 'settings/hotw/hands.json'),'{"schema":1,"wheels":{},"shifters":{}}',[Text.UTF8Encoding]::new($false))
 if($HubWeb){
  foreach($name in @('hotw_hub_session.json','hotw_hub_test_done.json')){
   $staleSignal=Join-Path $userRoot ('settings/'+$name)
   if(Test-Path -LiteralPath $staleSignal){Remove-Item -LiteralPath $staleSignal}
  }
  if(Test-Path -LiteralPath (Join-Path $userRoot 'hotw/characters/test_driver')){throw 'Reserved browser-test character already exists; preserving it.'}
  [IO.File]::WriteAllText((Join-Path $userRoot 'settings/hotw_hub_test_request.json'),'{"enabled":true}')
  [IO.File]::WriteAllText((Join-Path $userRoot 'settings/hotw/passengers.json'),'{"schema":1,"seats":{},"allowed":{"test_driver":false}}')
 }
 Copy-Item -LiteralPath $testArchive -Destination $installed
 $game=Start-Process -FilePath "$gameRoot/Bin64/BeamNG.drive.x64.exe" -WorkingDirectory $gameRoot -WindowStyle Hidden -PassThru
 Write-Output "Native horn validation started: $($game.Id)"
 $reportPath=Join-Path $userRoot 'settings/hotw_horn_validation.json'
 if($LocalHubOnly){$reportPath=Join-Path $userRoot 'settings/hotw_hub_validation.json'}
 if($OriginalDriver){$reportPath=Join-Path $userRoot 'settings/hotw_original_driver_validation.json'}
 if($CameraCull){$reportPath=Join-Path $userRoot 'settings/hotw_driver_cull_validation.json'}
 while(-not $game.HasExited -and ((Get-Date)-$started).TotalSeconds -lt $TimeoutSeconds){
  $sessionFile=Join-Path $userRoot 'settings/hotw_hub_session.json'
  if($HubWeb-and-not $ManualHub-and-not $hubTest-and(Test-Path -LiteralPath $sessionFile)-and(Get-Item -LiteralPath $sessionFile).LastWriteTime-gt $started){
   $hubEvidence=Join-Path $root 'Source/experiments/hub-web'
   New-Item -ItemType Directory -Path $hubEvidence -Force | Out-Null
   $hubTest=Start-Process -FilePath 'node' -ArgumentList @('Source/tests/hub_game_web_browser.js',$sessionFile) -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $hubEvidence 'native-browser.log') -RedirectStandardError (Join-Path $hubEvidence 'native-browser-errors.log')
  }
  if((Test-Path -LiteralPath $reportPath)-and(Get-Item -LiteralPath $reportPath).LastWriteTime -gt $started){
   $nativePending=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
   if($nativePending.success-and $HubWeb){
    $doneFile=Join-Path $userRoot 'settings/hotw_hub_test_done.json'
    if($ManualHub){if(-not(Test-Path -LiteralPath $doneFile)-or(Get-Item -LiteralPath $doneFile).LastWriteTime-lt $started){continue}}
    elseif(-not $hubTest-or-not $hubTest.HasExited){continue}
   }
   Copy-Item -LiteralPath $reportPath -Destination (Join-Path $evidence 'native-result.json') -Force
   Write-Output ('Native horn validation success='+(Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json).success);break
  }
  Start-Sleep -Seconds 2
 }
 Copy-Item -LiteralPath (Join-Path $userRoot 'beamng.log') -Destination (Join-Path $evidence 'native.log') -Force
 if(-not $CameraCull){Get-ChildItem -LiteralPath (Join-Path $userRoot 'settings') -Filter 'hotw_horn_press*.png' | Copy-Item -Destination $evidence -Force}
 if($OriginalDriver-and-not $CameraCull){Get-ChildItem -LiteralPath (Join-Path $userRoot 'settings') -Filter 'hotw_original_*.png' | Copy-Item -Destination $evidence -Force}
 if($CameraCull){Get-ChildItem -LiteralPath (Join-Path $userRoot 'settings') -Filter 'hotw_cull_*.png' | Where-Object LastWriteTime -GT $started | Copy-Item -Destination $evidence;Write-Output "Camera cull evidence: $evidence"}
 if(-not(Test-Path -LiteralPath $reportPath)-or(Get-Item -LiteralPath $reportPath).LastWriteTime -lt $started){throw 'No fresh native validation result.'}
 if($HubWeb-and $hubTest-and $hubTest.ExitCode-ne 0){throw 'Native Hub browser test failed; see Source/experiments/hub-web/native-browser-errors.log.'}
 $result=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
 if(-not $result.success){throw "Native horn test failed: $($result.error)"}
}finally{
 if($hubTest-and-not $hubTest.HasExited){Stop-Process -Id $hubTest.Id -Force;$hubTest.WaitForExit()}
 if($game-and-not $game.HasExited){Stop-Process -Id $game.Id -Force;$game.WaitForExit()}
 if(Test-Path -LiteralPath $installed){
  if((Get-FileHash -LiteralPath $installed).Hash -ne $testHash){throw 'Test package changed unexpectedly; preserving it and snapshots.'}
  Remove-Item -LiteralPath $installed
 }
 foreach($path in $packages.Keys){Move-Item -LiteralPath $packages[$path] -Destination $path}
 foreach($path in $snapshot.Keys){
  if($null-ne $snapshot[$path]){[IO.File]::WriteAllBytes($path,$snapshot[$path])}
  elseif(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path}
 }
 Write-Output 'Original packages and preferences restored.'
}
