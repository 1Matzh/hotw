# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
$ErrorActionPreference='Stop'
$testProject=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$testUser='G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'
if(Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue){throw 'Game must be closed before validation'}
$testArchive=Join-Path $testProject 'Dist/hotw-handbrake-test.zip'
Copy-Item -LiteralPath (Join-Path $testProject 'Dist/hotw-1.0.0.zip') -Destination $testArchive -Force
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip=[IO.Compression.ZipFile]::Open($testArchive,[IO.Compression.ZipArchiveMode]::Update)
try {
 $entry=$zip.GetEntry('scripts/hotw/modScript.lua')
 $reader=[IO.StreamReader]::new($entry.Open())
 try {$originalScript=$reader.ReadToEnd()}finally{$reader.Dispose()}
 $entry.Delete()
 $writer=[IO.StreamWriter]::new($zip.CreateEntry('scripts/hotw/modScript.lua').Open())
 try {
  $writer.WriteLine($originalScript)
  $writer.WriteLine("extensions.load('hotwHandbrakeValidation')")
  $writer.WriteLine("setExtensionUnloadMode('hotwHandbrakeValidation','manual')")
 }finally{$writer.Dispose()}
 [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,(Join-Path $PSScriptRoot 'game_handbrake_validation.lua'),'lua/ge/extensions/hotwHandbrakeValidation.lua')
}finally{$zip.Dispose()}
$testOriginal=@{}
foreach($testFile in (Get-ChildItem -LiteralPath (Join-Path $testUser 'settings/hotw') -File -Recurse -ErrorAction SilentlyContinue)){$testOriginal[$testFile.FullName]=[IO.File]::ReadAllBytes($testFile.FullName)}
foreach($testRelative in @('settings/hotw/hands.json','settings/hotw/interface.json','settings/settings.json','settings/game-settings.json','settings/postfxSettings.postfx','mods/db.json','hotw/hub-preferences.json','hotw/characters-changed.json')){
 $testPath=Join-Path $testUser $testRelative
 $testOriginal[$testPath]=if(Test-Path -LiteralPath $testPath){[IO.File]::ReadAllBytes($testPath)}else{$null}
}
$testReport=Join-Path $testUser 'settings/hotw_handbrake_validation.json'
$testStarted=Get-Date
$testProcess=$null
try{
 & "$testProject/Source/tools/Install.ps1" -UserFolder $testUser -ArchiveName 'hotw-handbrake-test.zip'
 $testProcess=Start-Process -FilePath 'G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe' -WorkingDirectory 'G:/SteamLibrary/steamapps/common/BeamNG.drive' -WindowStyle Hidden -PassThru
 Write-Output ('Validation game PID '+$testProcess.Id)
 $testResult=$null
 while(((Get-Date)-$testStarted).TotalSeconds -lt 300 -and -not $testProcess.HasExited){
  Start-Sleep -Seconds 3
  if((Test-Path -LiteralPath $testReport)-and(Get-Item -LiteralPath $testReport).LastWriteTime -gt $testStarted){
   try{$testResult=Get-Content -LiteralPath $testReport -Raw | ConvertFrom-Json}catch{}
   if($testResult.finished){break}
  }
 }
 if(-not $testResult.finished){throw 'No completed in-game validation report'}
 $evidence=Join-Path $testProject 'Source/experiments/handbrake'
 New-Item -ItemType Directory -Path $evidence -Force | Out-Null
 $testResult | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $evidence 'native-result.json') -Encoding utf8
 if(-not $testResult.success){throw $testResult.error}
 Write-Output ($testResult | ConvertTo-Json -Depth 12)
}finally{
 if($testProcess -and -not $testProcess.HasExited){Stop-Process -Id $testProcess.Id -Force;$testProcess.WaitForExit()}
 # The engine can retain its process briefly after the owned launcher exits.
 # Wait for normal teardown; never terminate an unrelated game process.
 $testExitDeadline=(Get-Date).AddSeconds(15)
 while((Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue)-and(Get-Date)-lt $testExitDeadline){Start-Sleep -Milliseconds 200}
 foreach($testPath in $testOriginal.Keys){if($null-ne $testOriginal[$testPath]){[IO.File]::WriteAllBytes($testPath,$testOriginal[$testPath])}elseif(Test-Path -LiteralPath $testPath){Remove-Item -LiteralPath $testPath}}
 & "$testProject/Source/tools/Install.ps1" -UserFolder $testUser
 if(Test-Path -LiteralPath $testArchive){Remove-Item -LiteralPath $testArchive}
}
