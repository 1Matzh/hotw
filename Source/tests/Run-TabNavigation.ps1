# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$userRoot='G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'
if(Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue){throw 'Close BeamNG before the native test.'}
$started=Get-Date
$game=$null
$prefs=Join-Path $userRoot 'settings/hotw/interface.json'
$original=if(Test-Path -LiteralPath $prefs){[IO.File]::ReadAllBytes($prefs)}else{$null}
$reportPath=Join-Path $userRoot 'settings/hotw_tab_navigation_result.json'
try{
  & "$root/Source/tools/Install.ps1" -UserFolder $userRoot -ArchiveName 'hotw-tab-navigation-test.zip'
  $game=Start-Process -FilePath 'G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe' -WorkingDirectory 'G:/SteamLibrary/steamapps/common/BeamNG.drive' -WindowStyle Hidden -PassThru
  Write-Output "Native tab regression started (PID $($game.Id))."
  while(-not $game.HasExited -and ((Get-Date)-$started).TotalSeconds -lt 240){Start-Sleep -Seconds 2}
  if(-not (Test-Path -LiteralPath $reportPath) -or (Get-Item -LiteralPath $reportPath).LastWriteTime -lt $started){throw 'No native regression report was produced.'}
  $report=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
  Copy-Item -LiteralPath $reportPath -Destination (Join-Path $root 'Source/experiments/tab-navigation-20261024/native-result.json')
  Copy-Item -LiteralPath (Join-Path $userRoot 'beamng.log') -Destination (Join-Path $root 'Source/experiments/tab-navigation-20261024/native.log')
  Get-ChildItem -LiteralPath (Join-Path $userRoot 'settings') -Filter 'hotw_tab_navigation*.png' | ForEach-Object {Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $root 'Source/experiments/tab-navigation-20261024')}
  Write-Output ($report.ui | Select-Object success,error,nativeTabs,reopened,released,categories | ConvertTo-Json -Depth 5)
  if(-not $report.success){throw 'Native tab regression failed.'}
}finally{
  if($game -and -not $game.HasExited){Stop-Process -Id $game.Id -Force;$game.WaitForExit()}
  if($null-ne $original){[IO.File]::WriteAllBytes($prefs,$original)}elseif(Test-Path -LiteralPath $prefs){Remove-Item -LiteralPath $prefs}
  & "$root/Source/tools/Install.ps1" -UserFolder $userRoot
  Write-Output 'Normal updated HOTW package restored.'
}
