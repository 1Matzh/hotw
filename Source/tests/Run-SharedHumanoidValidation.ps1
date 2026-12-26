# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
param([switch]$WithHub)
$ErrorActionPreference='Stop'
$sharedProject=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$sharedUser='G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'
if(Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue){throw 'Game must be closed before validation'}
$sharedOriginal=@{}
foreach($sharedFile in (Get-ChildItem -LiteralPath (Join-Path $sharedUser 'settings/hotw') -File -Recurse -ErrorAction SilentlyContinue)){$sharedOriginal[$sharedFile.FullName]=[IO.File]::ReadAllBytes($sharedFile.FullName)}
foreach($sharedRelative in @('settings/settings.json','settings/game-settings.json','settings/postfxSettings.postfx','mods/db.json','hotw/hub-preferences.json','hotw/characters-changed.json')){
 $sharedPath=Join-Path $sharedUser $sharedRelative
 $sharedOriginal[$sharedPath]=if(Test-Path -LiteralPath $sharedPath){[IO.File]::ReadAllBytes($sharedPath)}else{$null}
}
$sharedReport=Join-Path $sharedUser 'settings/hotw_shared_humanoid_validation.json'
$sharedStarted=Get-Date
$sharedProcess=$null
try{
 & "$sharedProject/Source/tools/Install.ps1" -UserFolder $sharedUser -ArchiveName 'hotw-shared-rig-test.zip'
 $sharedProcess=Start-Process -FilePath 'G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe' -WorkingDirectory 'G:/SteamLibrary/steamapps/common/BeamNG.drive' -WindowStyle Hidden -PassThru
 Write-Output ('Validation game PID '+$sharedProcess.Id)
 $sharedResult=$null
 while(((Get-Date)-$sharedStarted).TotalSeconds -lt 300 -and -not $sharedProcess.HasExited){
  Start-Sleep -Seconds 3
  if((Test-Path -LiteralPath $sharedReport)-and(Get-Item -LiteralPath $sharedReport).LastWriteTime -gt $sharedStarted){
   try{$sharedResult=Get-Content -LiteralPath $sharedReport -Raw | ConvertFrom-Json}catch{}
   if($sharedResult.finished){break}
  }
 }
 if(-not $sharedResult.finished){throw 'No completed in-game validation report'}
 $sharedResult | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath "$sharedProject/temp/skeleton-migration/game-validation.json" -Encoding utf8
 Write-Output ($sharedResult | ConvertTo-Json -Depth 12)
 if(-not $sharedResult.success){throw $sharedResult.error}
 if($WithHub){
  & 'C:/Program Files/nodejs/node.exe' "$sharedProject/Source/tests/hub_game_web_browser.js" (Join-Path $sharedUser 'settings/hotw_hub_session.json')
  if($LASTEXITCODE-ne 0){throw 'Addon browser validation failed'}
 }
}finally{
 if($sharedProcess -and -not $sharedProcess.HasExited){Stop-Process -Id $sharedProcess.Id -Force;$sharedProcess.WaitForExit()}
 # The engine can retain its process briefly after the owned launcher exits.
 # Wait for normal teardown; never terminate an unrelated game process.
 $sharedExitDeadline=(Get-Date).AddSeconds(15)
 while((Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue)-and(Get-Date)-lt $sharedExitDeadline){Start-Sleep -Milliseconds 200}
 foreach($sharedPath in $sharedOriginal.Keys){if($null-ne $sharedOriginal[$sharedPath]){[IO.File]::WriteAllBytes($sharedPath,$sharedOriginal[$sharedPath])}elseif(Test-Path -LiteralPath $sharedPath){Remove-Item -LiteralPath $sharedPath}}
 & "$sharedProject/Source/tools/Install.ps1" -UserFolder $sharedUser
}
