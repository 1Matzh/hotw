# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
param([int]$TimeoutSeconds=310,[switch]$Isolated)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$userRoot=(Resolve-Path 'G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current').Path
$evidence=Join-Path $root 'Source/experiments/hand-refinement'
$gameRoot='G:/SteamLibrary/steamapps/common/BeamNG.drive'
if(Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue){throw 'Close BeamNG before validation.'}
$testArchive=Join-Path $root 'Dist/hotw-hand-refinement-test.zip'
$testHash=(Get-FileHash -LiteralPath $testArchive).Hash
$installed=Join-Path $userRoot 'mods/hotw-1.0.0.zip'
$packages=@{};$snapshot=@{};$game=$null
foreach($relative in @('settings/hotw_hand_anchor_request.json','mods/db.json','settings/settings.json','settings/game-settings.json','settings/hotw/wheels.json','settings/hotw/body.json','settings/hotw/hands.json','settings/hotw/feet.json','settings/hotw/interface.json','settings/hotw/pedals.json','settings/hotw/character.json','settings/hotw/passengers.json')){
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
 Copy-Item -LiteralPath $testArchive -Destination $installed
 $game=Start-Process -FilePath "$gameRoot/Bin64/BeamNG.drive.x64.exe" -WorkingDirectory $gameRoot -WindowStyle Hidden -PassThru
 Write-Output "Native hand refinement validation started: $($game.Id)"
 $reportPath=Join-Path $userRoot 'settings/hotw_hand_refinement_result.json'
 while(-not $game.HasExited -and ((Get-Date)-$started).TotalSeconds -lt $TimeoutSeconds){
  if((Test-Path -LiteralPath $reportPath)-and(Get-Item -LiteralPath $reportPath).LastWriteTime -gt $started){
   Copy-Item -LiteralPath $reportPath -Destination (Join-Path $evidence 'native-result.json') -Force
   $native=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
   Write-Output ('Native result: success='+$native.success+'; error='+$native.error);break
  }
  Start-Sleep -Seconds 2
 }
 Copy-Item -LiteralPath (Join-Path $userRoot 'beamng.log') -Destination (Join-Path $evidence 'native.log') -Force
 Get-ChildItem -LiteralPath (Join-Path $userRoot 'settings') -Filter 'hotw_hand_refinement*.png' | Copy-Item -Destination $evidence -Force
 if(-not(Test-Path -LiteralPath $reportPath)-or(Get-Item -LiteralPath $reportPath).LastWriteTime -lt $started){throw 'No fresh native validation result.'}
 $result=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
 if(-not $result.success){throw "Native hand refinement test failed: $($result.error)"}
}finally{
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
