# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
$ErrorActionPreference='Stop'
$migrationProject=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$migrationCharacters=(Resolve-Path -LiteralPath 'G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current/hotw/characters').Path
if(Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue){throw 'Close the validation game before migrating character files'}
$migrationBackup=Join-Path $migrationProject 'Source/backups/installed-characters-before-shared-rig'
New-Item -ItemType Directory -Path $migrationBackup -Force | Out-Null
$migrationChanged=@()
$migrationCatalog=Get-Content -LiteralPath (Join-Path $migrationProject 'Source/mod/hotw/characters.json') -Raw | ConvertFrom-Json
foreach($migrationId in @($migrationCatalog.characters | Where-Object id -NE 'default' | ForEach-Object id)){
 $migrationDestination=[IO.Path]::GetFullPath((Join-Path $migrationCharacters $migrationId))
 if(-not $migrationDestination.StartsWith($migrationCharacters+[IO.Path]::DirectorySeparatorChar)){throw 'Unexpected character destination'}
 if(-not(Test-Path -LiteralPath $migrationDestination)){continue}
 $migrationOwnership=Join-Path $migrationDestination 'hotw-installed.json'
 if(-not(Test-Path -LiteralPath $migrationOwnership)){continue}
 $migrationSource=Join-Path $migrationProject ('Source/mod/hotw/characters/'+$migrationId)
 foreach($migrationName in @('fullbody.xml','fullbody.json','feet.json')){
  $migrationTarget=Join-Path $migrationDestination $migrationName
  $migrationOld=Join-Path $migrationBackup ($migrationId+'-'+$migrationName)
  if(-not(Test-Path -LiteralPath $migrationOld)){Copy-Item -LiteralPath $migrationTarget -Destination $migrationOld}
  Copy-Item -LiteralPath (Join-Path $migrationSource $migrationName) -Destination $migrationTarget -Force
 }
 $migrationMarker=Join-Path $migrationDestination 'hotw-installed.json'
 if(Test-Path -LiteralPath $migrationMarker){
  $migrationOld=Join-Path $migrationBackup ($migrationId+'-hotw-installed.json')
  if(-not(Test-Path -LiteralPath $migrationOld)){Copy-Item -LiteralPath $migrationMarker -Destination $migrationOld}
  $migrationValue=Get-Content -LiteralPath $migrationMarker -Raw | ConvertFrom-Json -AsHashtable
  $migrationValue.skeleton='hotw-humanoid-v4'
  $migrationValue.revision=(Get-FileHash -LiteralPath (Join-Path $migrationDestination 'fullbody.xml')).Hash.ToLowerInvariant()
  $migrationValue | ConvertTo-Json -Depth 100 | Set-Content -LiteralPath $migrationMarker -Encoding utf8
 }
 $migrationChanged+=$migrationId
}
@{characters=$migrationChanged;backup=$migrationBackup;skeleton='hotw-humanoid-v4'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $migrationProject 'temp/skeleton-migration/installed-characters.json') -Encoding utf8
Write-Output ('Converted installed characters: '+($migrationChanged -join ', '))
