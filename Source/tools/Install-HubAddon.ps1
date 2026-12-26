# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
param([Parameter(Mandatory=$true)][string]$UserFolder)
$ErrorActionPreference='Stop'
if(Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue){throw 'Close BeamNG.drive before installing the addon.'}
$projectRoot=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$version=(Get-Content -LiteralPath (Join-Path $PSScriptRoot 'hub/addon-version.json') -Raw | ConvertFrom-Json).version
$archiveName='hotw-hub-addon-'+$version+'.zip'
$source=Join-Path $projectRoot ('Dist/'+$archiveName)
$modsRoot=(Resolve-Path -LiteralPath (Join-Path $UserFolder 'mods')).Path
$destination=Join-Path $modsRoot $archiveName
$legacy=@(Get-ChildItem -LiteralPath $modsRoot -File | Where-Object { $_.Name -match '^hotw-hub-addon-\d+\.\d+\.\d+\.zip$' -and $_.FullName -ne $destination })
foreach($file in $legacy){
  if($file.DirectoryName-ne[IO.Path]::GetFullPath($modsRoot)){throw 'Unexpected addon archive path'}
  $backup=Join-Path $projectRoot ('Source/backups/hub-addon-'+$file.BaseName+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss-fff')+'.zip')
  Copy-Item -LiteralPath $file.FullName -Destination $backup
}
if((Test-Path -LiteralPath $destination)-and(Get-FileHash -LiteralPath $destination).Hash-ne(Get-FileHash -LiteralPath $source).Hash){
  $backup=Join-Path $projectRoot ('Source/backups/hub-addon-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.zip')
  Copy-Item -LiteralPath $destination -Destination $backup
}
Copy-Item -LiteralPath $source -Destination $destination -Force
if((Get-FileHash -LiteralPath $source).Hash-ne(Get-FileHash -LiteralPath $destination).Hash){throw 'Installed addon does not match Dist.'}
foreach($file in $legacy){Remove-Item -LiteralPath $file.FullName}
Write-Output "Installed independent Hub addon: $destination"
