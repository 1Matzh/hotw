# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
$ErrorActionPreference='Stop'
$updaterProject=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$updaterUser='G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'
if(Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue){throw 'Close the game before updater validation'}
$updaterOriginal=@{}
foreach($relative in @('mods/db.json','hotw/hub-addon-update.json','hotw/hub-preferences.json')){
 $file=Join-Path $updaterUser $relative
 $updaterOriginal[$file]=if(Test-Path -LiteralPath $file){[IO.File]::ReadAllBytes($file)}else{$null}
}
$updaterStart=Get-Date;$updaterProcess=$null
try{
 foreach($relative in @('settings/hotw_auto_update_done.json','hotw/hub-addon-update.json')){
  $file=Join-Path $updaterUser $relative;if(Test-Path -LiteralPath $file){Remove-Item -LiteralPath $file}
 }
 & "$updaterProject/Source/tools/Install.ps1" -UserFolder $updaterUser -ArchiveName 'hotw-updater-test.zip'
 Copy-Item -LiteralPath "$updaterProject/Dist/hotw-updater-addon-test.zip" -Destination (Join-Path $updaterUser 'mods/hotw-hub-addon-1.0.0.zip') -Force
 $updaterProcess=Start-Process -FilePath 'G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe' -WorkingDirectory 'G:/SteamLibrary/steamapps/common/BeamNG.drive' -WindowStyle Hidden -PassThru
 $session=Join-Path $updaterUser 'settings/hotw_auto_update_session.json'
 while(((Get-Date)-$updaterStart).TotalSeconds-lt 100){
  if((Test-Path -LiteralPath $session)-and(Get-Item -LiteralPath $session).LastWriteTime-gt $updaterStart){break}
  Start-Sleep -Seconds 2
 }
 if(-not(Test-Path -LiteralPath $session)-or(Get-Item -LiteralPath $session).LastWriteTime-le $updaterStart){throw 'No updater session from the game'}
 & 'C:/Program Files/nodejs/node.exe' "$updaterProject/Source/tests/hub_native_updater.js" $updaterUser
 if($LASTEXITCODE-ne 0){throw 'Native updater validation failed'}
 $report=Join-Path $updaterUser 'settings/hotw_auto_update_validation.json'
 $result=$null
 for($attempt=0;$attempt-lt 20;$attempt++){
  if((Test-Path -LiteralPath $report)-and(Get-Item -LiteralPath $report).LastWriteTime-gt $updaterStart){$result=Get-Content -LiteralPath $report -Raw | ConvertFrom-Json;if($result.finished){break}}
  Start-Sleep -Milliseconds 500
 }
 if(-not$result.success){throw 'Native restart/remount verification failed'}
 $result|ConvertTo-Json -Depth 10|Set-Content -LiteralPath "$updaterProject/temp/addon-updater/native-game.json" -Encoding utf8
}finally{
 if($updaterProcess-and-not$updaterProcess.HasExited){Stop-Process -Id $updaterProcess.Id -Force;$updaterProcess.WaitForExit()}
 $deadline=(Get-Date).AddSeconds(15)
 while((Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue)-and(Get-Date)-lt$deadline){Start-Sleep -Milliseconds 200}
 foreach($file in $updaterOriginal.Keys){if($null-ne$updaterOriginal[$file]){[IO.File]::WriteAllBytes($file,$updaterOriginal[$file])}elseif(Test-Path -LiteralPath $file){Remove-Item -LiteralPath $file}}
 & "$updaterProject/Source/tools/Install.ps1" -UserFolder $updaterUser
 & "$updaterProject/Source/tools/Install-HubAddon.ps1" -UserFolder $updaterUser
}
