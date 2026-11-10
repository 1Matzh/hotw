# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
param([int]$TimeoutSeconds=180,[string]$InstalledArchiveName)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$userRoot='G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'
$evidence=Join-Path $root 'Source/experiments/ui-grip'
if(Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue){throw 'Close BeamNG before validation.'}
$version=(Get-Content -LiteralPath (Join-Path $root 'Source/mod/mod_info/handsonthewheel/info.json') -Raw | ConvertFrom-Json).version
if($InstalledArchiveName -and $InstalledArchiveName -notmatch '^hotw-\d+\.\d+\.\d+\.zip$'){throw 'Invalid installed HOTW archive name.'}
$installed=if($InstalledArchiveName){Join-Path $userRoot "mods/gameplay/$InstalledArchiveName"}else{Join-Path $userRoot "mods/gameplay/hotw-$version.zip"}
if(-not $InstalledArchiveName -and -not(Test-Path -LiteralPath $installed)){$installed=Join-Path $userRoot 'mods/gameplay/hotw-0.4.1.zip'}
if(-not(Test-Path -LiteralPath $installed)){throw 'Installed HOTW archive not found.'}
$backup=Join-Path $evidence 'installed-before-validation.zip'
Copy-Item -LiteralPath $installed -Destination $backup -Force
$snapshot=@{}
foreach($relative in @('mods/db.json','settings/settings.json','settings/game-settings.json','settings/hotw/wheels.json','settings/hotw/body.json','settings/hotw/hands.json','settings/hotw/feet.json','settings/hotw/interface.json','settings/hotw/pedals.json','settings/hotw/character.json','settings/hotw/passengers.json')){
 $path=Join-Path $userRoot $relative
 $snapshot[$path]=if(Test-Path -LiteralPath $path){[IO.File]::ReadAllBytes($path)}else{$null}
}
$started=Get-Date;$game=$null
try{
 $testArchive=Join-Path $evidence '../../../Dist/hotw-tab-navigation-test.zip'
 Copy-Item -LiteralPath $testArchive -Destination $installed -Force
 if((Get-FileHash -LiteralPath $testArchive).Hash -ne (Get-FileHash -LiteralPath $installed).Hash){throw 'Validation package copy did not match the completed archive.'}
 $game=Start-Process -FilePath 'G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe' -WorkingDirectory 'G:/SteamLibrary/steamapps/common/BeamNG.drive' -WindowStyle Hidden -PassThru
 $reportPath=Join-Path $userRoot 'settings/hotw_tab_navigation_result.json'
 while(-not $game.HasExited -and ((Get-Date)-$started).TotalSeconds -lt $TimeoutSeconds){
  if((Test-Path -LiteralPath $reportPath)-and(Get-Item -LiteralPath $reportPath).LastWriteTime -gt $started){
   Copy-Item -LiteralPath $reportPath -Destination (Join-Path $evidence 'normal-result.json')
   Get-Content -LiteralPath $reportPath -Raw;break
  }
  Start-Sleep -Seconds 2
 }
 Get-ChildItem -LiteralPath (Join-Path $userRoot 'settings') -Filter 'hotw_ui_grip*.png' | Copy-Item -Destination $evidence -Force
 Copy-Item -LiteralPath (Join-Path $userRoot 'beamng.log') -Destination (Join-Path $evidence 'normal.log')
 if(-not(Test-Path -LiteralPath $reportPath)-or(Get-Item -LiteralPath $reportPath).LastWriteTime -lt $started){throw 'No fresh native result.'}
 $result=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
 if(-not $result.success){throw "Native interface test failed: $($result.error) $($result.ui.error)"}
}finally{
 if($game-and-not $game.HasExited){Stop-Process -Id $game.Id -Force;$game.WaitForExit()}
 Copy-Item -LiteralPath $backup -Destination $installed -Force
 foreach($path in $snapshot.Keys){
  if($null-ne $snapshot[$path]){[IO.File]::WriteAllBytes($path,$snapshot[$path])}
  elseif(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path}
 }
}
