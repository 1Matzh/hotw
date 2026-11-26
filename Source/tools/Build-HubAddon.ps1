# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
param([string]$ArchiveName = 'hotw-hub-addon-1.0.0.zip')
$ErrorActionPreference = 'Stop'
if ($ArchiveName -ne [IO.Path]::GetFileName($ArchiveName) -or -not $ArchiveName.EndsWith('.zip')) { throw 'ArchiveName must be a ZIP filename.' }
$projectRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$addonRoot = Join-Path $projectRoot 'Source/addons/hotw-hub/mod'
$addonInfo=Get-Content -LiteralPath (Join-Path $addonRoot 'hotw/hub/addon.json') -Raw | ConvertFrom-Json
$uiVersion=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'hub/addon-version.json') -Raw | ConvertFrom-Json
if($addonInfo.version-ne$uiVersion.version){throw 'Addon marker and update detector versions differ.'}
& python (Join-Path $PSScriptRoot 'hub/build_site.py') (Join-Path $addonRoot 'hotw/hub')
if ($LASTEXITCODE -ne 0) { throw 'Could not build the addon interface.' }
Add-Type -AssemblyName System.IO.Compression.FileSystem
$destination = Join-Path $projectRoot ('Dist/' + $ArchiveName)
$temporary = Join-Path $projectRoot 'Dist/hotw-hub-addon.build.zip'
New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary }
try {
  [IO.Compression.ZipFile]::CreateFromDirectory($addonRoot, $temporary, [IO.Compression.CompressionLevel]::Optimal, $false)
  $check = [IO.Compression.ZipFile]::OpenRead($temporary)
  try {
    foreach ($required in @('hotw/hub/addon.json','hotw/hub/index.html','lua/common/hotw/hubAddon.lua','lua/common/hotw/hubBridge.lua','lua/common/hotw/hubValidation.lua','lua/common/hotw/hubUpdater.lua','lua/common/hotw/hubSignature.lua','hotw/hub/update-key.json')) {
      if ($null -eq $check.GetEntry($required)) { throw "Missing addon entry: $required" }
    }
    if ($check.GetEntry('lua/ge/extensions/hotw.lua') -or $check.GetEntry('hotw/characters.json')) { throw 'Addon must not replace standalone core files.' }
    Write-Output "Verified $($check.Entries.Count) addon entries."
  } finally { $check.Dispose() }
  if (Test-Path -LiteralPath $destination) { [IO.File]::Replace($temporary,$destination,[System.Management.Automation.Language.NullString]::Value) }
  else { [IO.File]::Move($temporary,$destination) }
} finally { if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary } }
Get-FileHash -LiteralPath $destination -Algorithm SHA256
