# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
param([ValidateSet('before','after')][string]$Variant='after')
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
$sharedReport=Join-Path $sharedUser 'settings/hotw_driver_cull_validation.json'
$sharedStarted=Get-Date
$sharedProcess=$null
try{
 & "$sharedProject/Source/tools/Install.ps1" -UserFolder $sharedUser -ArchiveName ('hotw-cull-'+$Variant+'.zip')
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
 $evidence=Join-Path $sharedProject ('Source/experiments/character-culling/'+$Variant)
 New-Item -ItemType Directory -Path $evidence -Force | Out-Null
 $sharedResult | ConvertTo-Json -Depth 35 | Set-Content -LiteralPath (Join-Path $evidence 'native-result.json') -Encoding utf8
 if(-not $sharedResult.success){throw $sharedResult.error}
 foreach($sample in $sharedResult.samples){foreach($key in @('visibleImage','hiddenImage')){
  $name=$sample.$key;if($name -notmatch '^hotw_cull_[a-zA-Z0-9_-]+$'){throw 'Unexpected capture name'}
  $image=Join-Path $sharedUser ('settings/'+$name+'.png')
  Copy-Item -LiteralPath $image -Destination (Join-Path $evidence ($name+'.png'))
  Remove-Item -LiteralPath $image
 }}
 Write-Output ('Captured '+$sharedResult.samples.Count+' camera samples for '+$Variant)
}finally{
 if($sharedProcess -and -not $sharedProcess.HasExited){Stop-Process -Id $sharedProcess.Id -Force;$sharedProcess.WaitForExit()}
 # The engine can retain its process briefly after the owned launcher exits.
 # Wait for normal teardown; never terminate an unrelated game process.
 $sharedExitDeadline=(Get-Date).AddSeconds(15)
 while((Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue)-and(Get-Date)-lt $sharedExitDeadline){Start-Sleep -Milliseconds 200}
 foreach($sharedPath in $sharedOriginal.Keys){if($null-ne $sharedOriginal[$sharedPath]){[IO.File]::WriteAllBytes($sharedPath,$sharedOriginal[$sharedPath])}elseif(Test-Path -LiteralPath $sharedPath){Remove-Item -LiteralPath $sharedPath}}
 & "$sharedProject/Source/tools/Install.ps1" -UserFolder $sharedUser
}
