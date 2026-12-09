# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
param([string]$UserFolder, [string]$ArchiveName)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$version = (Get-Content -LiteralPath (Join-Path $projectRoot 'Source/mod/mod_info/handsonthewheel/info.json') -Raw | ConvertFrom-Json).version
$releaseName = "hotw-$version.zip"
if (-not $ArchiveName) { $ArchiveName = $releaseName }
if ($ArchiveName -ne [IO.Path]::GetFileName($ArchiveName) -or -not $ArchiveName.EndsWith('.zip')) { throw 'ArchiveName must be a ZIP filename.' }
$archivePath = Join-Path (Join-Path $projectRoot 'Dist') $ArchiveName
if (-not (Test-Path -LiteralPath $archivePath)) { throw 'Run Build.ps1 first.' }
if (Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue) {
  throw 'Close BeamNG.drive and its launcher before installing this build.'
}
if (-not $UserFolder) {
  $configPath = Join-Path $env:LOCALAPPDATA 'BeamNG\BeamNG.drive.ini'
  $configText = Get-Content -LiteralPath $configPath -Raw
  $match = [regex]::Match($configText, '(?m)^userFolder\s*=\s*(.+)\s*$')
  if (-not $match.Success) { throw 'Launcher userFolder not found; supply -UserFolder.' }
  $UserFolder = $match.Groups[1].Value.Trim()
}
$userRoot = (Resolve-Path -LiteralPath $UserFolder).Path
if (Test-Path -LiteralPath (Join-Path $userRoot 'current\mods')) {
  $modsRoot = Join-Path $userRoot 'current\mods'
} elseif (Test-Path -LiteralPath (Join-Path $userRoot 'mods')) {
  $modsRoot = Join-Path $userRoot 'mods'
} else { throw "Cannot find an existing mods folder under $userRoot" }
$destination = Join-Path $modsRoot $releaseName
$legacyArchives = @(Get-ChildItem -LiteralPath $modsRoot -File -Filter '*.zip' | Where-Object {
  $_.FullName -ne $destination -and $_.Name -match '^(?:handsonthewheels?(?:[-.].*)?|hotw-[0-9].*)\.zip$'
})
$archiveHash = (Get-FileHash -LiteralPath $archivePath).Hash
$previousArchives = @(@($destination) + @($legacyArchives | ForEach-Object FullName)) | Where-Object { (Test-Path -LiteralPath $_) -and (Get-FileHash -LiteralPath $_).Hash -ne $archiveHash }
if ($previousArchives) {
  $backupRoot = Join-Path $projectRoot 'Source\backups'
  New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
  foreach ($previousArchive in $previousArchives) {
    $backupPath = Join-Path $backupRoot ('handsonthewheel-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '.zip')
    while (Test-Path -LiteralPath $backupPath) {
      Start-Sleep -Milliseconds 1
      $backupPath = Join-Path $backupRoot ('handsonthewheel-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '.zip')
    }
    Copy-Item -LiteralPath $previousArchive -Destination $backupPath
  }
  # Keep a small rollback window rather than accumulating every test install.
  $oldBackups = Get-ChildItem -LiteralPath $backupRoot -File |
    Where-Object Name -Match '^handsonthewheels?-\d{8}-\d{6}-\d{3}\.zip$' |
    Sort-Object -Property { $_.BaseName -replace '^handsonthewheels?-', '' } -Descending | Select-Object -Skip 3
  foreach ($backup in $oldBackups) {
    if ($backup.DirectoryName -ne [IO.Path]::GetFullPath($backupRoot)) { throw 'Unexpected backup path.' }
    Remove-Item -LiteralPath $backup.FullName
  }
}
Copy-Item -LiteralPath $archivePath -Destination $destination -Force
if ($archiveHash -ne (Get-FileHash -LiteralPath $destination).Hash) {
  throw 'Installed archive does not match Dist.'
}
foreach ($legacyArchive in $legacyArchives) {
  if ($legacyArchive.DirectoryName -ne [IO.Path]::GetFullPath($modsRoot)) { throw 'Unexpected legacy archive path.' }
  Remove-Item -LiteralPath $legacyArchive.FullName
}
Write-Output "Installed and verified: $destination"
