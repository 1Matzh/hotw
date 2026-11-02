# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
param([switch]$NoUi,[switch]$Isolated)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$userRoot='G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'
$normalUserRoot=$userRoot
if($Isolated){
 $userRoot=Join-Path ([IO.Path]::GetTempPath()) 'hotw-idle-validation'
 New-Item -ItemType Directory -Path (Join-Path $userRoot 'mods'),(Join-Path $userRoot 'settings') -Force | Out-Null
}
if(Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue){throw 'Close BeamNG before native validation.'}
$evidence=Join-Path $root 'Source/experiments/clutch-0.4.1'
New-Item -ItemType Directory -Path $evidence -Force | Out-Null
$prefs=Join-Path $userRoot 'settings/hotw/interface.json'
$original=if(Test-Path -LiteralPath $prefs){[IO.File]::ReadAllBytes($prefs)}else{$null}
$started=Get-Date
$game=$null
try{
 & "$root/Source/tools/Install.ps1" -UserFolder $userRoot -ArchiveName 'hotw-clutch-test.zip'
 $launch=@{FilePath='G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe';WorkingDirectory='G:/SteamLibrary/steamapps/common/BeamNG.drive';WindowStyle='Hidden';PassThru=$true}
 $launchArgs=@()
 if($Isolated){$launchArgs+=@('-userpath',('"'+$userRoot+'"'))}
 if($NoUi){$launchArgs+='-noui'}
 if($launchArgs.Count){$launch.ArgumentList=$launchArgs}
 $game=Start-Process @launch
 Write-Output "Native clutch validation started (PID $($game.Id))."
 while(-not $game.HasExited -and ((Get-Date)-$started).TotalSeconds -lt 300){Start-Sleep -Seconds 2}
 $reportPath=Join-Path $userRoot 'settings/hotw_clutch_result.json'
 if(-not (Test-Path -LiteralPath $reportPath) -or (Get-Item -LiteralPath $reportPath).LastWriteTime -lt $started){throw ('No new native report was produced. Exit code: '+$game.ExitCode+'; user folder: '+$userRoot)}
 $report=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
 Copy-Item -LiteralPath $reportPath -Destination (Join-Path $evidence 'result.json')
 Copy-Item -LiteralPath (Join-Path $userRoot 'beamng.log') -Destination (Join-Path $evidence 'beamng.log')
 Write-Output ($report | ConvertTo-Json -Depth 8)
 if(-not $report.success){throw 'Native clutch validation failed.'}
}finally{
 if($game -and -not $game.HasExited){Stop-Process -Id $game.Id -Force;$game.WaitForExit()}
 if($null-ne $original){[IO.File]::WriteAllBytes($prefs,$original)}elseif(Test-Path -LiteralPath $prefs){Remove-Item -LiteralPath $prefs}
 & "$root/Source/tools/Install.ps1" -UserFolder $normalUserRoot
 Write-Output 'Normal 0.4.1 installed and player preferences restored.'
}
