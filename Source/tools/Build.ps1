# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
param([string]$ArchiveName = 'hotw-0.6.0.zip',[switch]$BundleCharacters)
$ErrorActionPreference = 'Stop'
if ($ArchiveName -ne [IO.Path]::GetFileName($ArchiveName) -or -not $ArchiveName.EndsWith('.zip')) { throw 'ArchiveName must be a ZIP filename.' }
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$projectRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$modRoot = Join-Path $projectRoot 'Source\mod'
$distRoot = Join-Path $projectRoot 'Dist'
$archivePath = Join-Path $distRoot $ArchiveName
$manifest = @(Get-Content -LiteralPath (Join-Path $projectRoot 'Source/package-files.txt') | Where-Object { $_ -and -not $_.StartsWith('#') })
$actual = @(Get-ChildItem -LiteralPath $modRoot -Recurse -File | ForEach-Object { $_.FullName.Substring($modRoot.Length + 1).Replace('\', '/') })
$differences = @(Compare-Object $manifest $actual)
if ($differences.Count) { throw ('Runtime files differ from Source/package-files.txt: ' + (($differences | ForEach-Object InputObject) -join ', ')) }
$layout=Get-Content -LiteralPath (Join-Path $projectRoot 'Source/package-layout.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if($layout.schema -ne 1){throw 'Run prepare_runtime_package.py before building.'}
foreach($entry in $layout.excluded){
  if($entry -notin $manifest -or $entry -notmatch '^hotw/.+\.(?:png|dds)$'){throw "Invalid texture exclusion: $entry"}
}
$overrides=@{}
foreach($property in $layout.overrides.PSObject.Properties){
  $source=Join-Path $modRoot $property.Name
  if($property.Name -notin $manifest -or (Get-FileHash -LiteralPath $source).Hash -ne $property.Value.sourceHash){throw "Package layout is stale for $($property.Name); run prepare_runtime_package.py."}
  $overrides[$property.Name]=$property.Value.content
}
$temporaryPath = Join-Path $distRoot 'handsonthewheel.build.zip'
New-Item -ItemType Directory -Path $distRoot -Force | Out-Null

# Validate JSON before replacing the previous build.
Get-ChildItem -LiteralPath $modRoot -Recurse -Filter '*.json' | ForEach-Object {
  Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8 | ConvertFrom-Json | Out-Null
}
$characterCatalog = Get-Content -LiteralPath (Join-Path $modRoot 'hotw/characters.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if ($characterCatalog.schema -ne 1 -or -not $characterCatalog.characters -or -not ($characterCatalog.characters | Where-Object id -EQ 'default')) { throw 'Invalid driver character catalog.' }
foreach ($character in $characterCatalog.characters) {
  foreach ($field in @('model','meshes','feet','materials','thumbnail')) {
    $entry = $character.$field.TrimStart('/')
    if ($entry.Contains('..') -or $entry.Contains('\') -or $entry -notin $manifest) { throw "Missing packaged character asset: $entry" }
  }
}
if (-not $BundleCharacters) {
  $characterCatalog.characters = @($characterCatalog.characters | Where-Object id -EQ 'default')
  $overrides['hotw/characters.json'] = $characterCatalog
  $colors = $overrides['hotw/characterColors.json']
  $colors.characters = [pscustomobject]@{default=$colors.characters.default}
}
$helperBuild = Join-Path $projectRoot 'Source/experiments/hub-build'
$helperSource = Join-Path $PSScriptRoot 'hotw_character_catalog.py'
$hubSource = Join-Path $PSScriptRoot 'hub'
$helperExe = Join-Path $helperBuild 'HOTW-Hub.exe'
$helperEntry = 'hotw/tools/HOTW-Hub.exe'
$helperManifestEntry = 'hotw/tools/hub.json'
$pythonLicense = python -c "from pathlib import Path; import sys; print(Path(sys.base_prefix) / 'LICENSE.txt')"
$pyInstallerLicense = python -c "from importlib.metadata import distribution; d = distribution('pyinstaller'); print(next(d.locate_file(p) for p in d.files if p.name == 'COPYING.txt'))"
if (-not (Test-Path -LiteralPath $pythonLicense) -or -not (Test-Path -LiteralPath $pyInstallerLicense)) {
  throw 'Missing third-party license text for the catalog helper.'
}
$inputs = @(Get-ChildItem -LiteralPath $hubSource -File)
$inputs += Get-Item -LiteralPath $helperSource
if (-not (Test-Path -LiteralPath $helperExe) -or
    ($inputs | Where-Object LastWriteTimeUtc -GT (Get-Item -LiteralPath $helperExe).LastWriteTimeUtc)) {
  python (Join-Path $hubSource 'build.py') $helperBuild
  if ($LASTEXITCODE -ne 0) { throw 'The HOTW Hub build failed.' }
}
$helperManifest = @{
  size = (Get-Item -LiteralPath $helperExe).Length
  sha256 = (Get-FileHash -LiteralPath $helperExe -Algorithm SHA256).Hash.ToLowerInvariant()
}
try {
  $zip = [IO.Compression.ZipFile]::Open($temporaryPath, [IO.Compression.ZipArchiveMode]::Create)
  try {
    foreach ($file in (Get-ChildItem -LiteralPath $modRoot -Recurse -File | Sort-Object FullName)) {
      $entryName = $file.FullName.Substring($modRoot.Length + 1).Replace('\', '/')
      if($entryName -in $layout.excluded){continue}
      if(-not $BundleCharacters -and ($entryName.StartsWith('hotw/characters/') -or
          ($entryName.StartsWith('ui/ui-vue/mods/hotw/assets/characters/') -and -not $entryName.EndsWith('/default.png')))){continue}
      if($overrides.ContainsKey($entryName)){
        $entry=$zip.CreateEntry($entryName)
        $stream=$entry.Open()
        try{$bytes=[Text.UTF8Encoding]::new($false).GetBytes(($overrides[$entryName] | ConvertTo-Json -Depth 100));$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
      }else{[IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $file.FullName, $entryName) | Out-Null}
    }
    [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $helperExe, $helperEntry) | Out-Null
    [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $pythonLicense, 'hotw/tools/python-license.txt') | Out-Null
    [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $pyInstallerLicense, 'hotw/tools/pyinstaller-license.txt') | Out-Null
    $writer = [IO.StreamWriter]::new($zip.CreateEntry($helperManifestEntry).Open())
    try { $writer.Write(($helperManifest | ConvertTo-Json -Compress)) } finally { $writer.Dispose() }
  } finally { $zip.Dispose() }
  $check = [IO.Compression.ZipFile]::OpenRead($temporaryPath)
  try {
    if ($check.GetEntry($helperEntry).Length -ne $helperManifest.size -or $null -eq $check.GetEntry($helperManifestEntry)) {
      throw 'Missing or incomplete catalog helper in the package.'
    }
    foreach ($required in @('hotw/characters.json','lua/common/hotw/characters.lua','ui/ui-vue/mods/hotw/CharacterPanel.vue')) {
      if ($null -eq $check.GetEntry($required)) { throw "Missing character selection asset: $required" }
    }
    if ($null -eq $check.GetEntry('hotw/feetDefaults.json')) { throw 'Missing approved default foot poses.' }
    foreach ($required in @('hotw/bodyDefaults.json','lua/common/hotw/calibrationFiles.lua','lua/common/hotw/cameraPolicy.lua')) {
      if ($null -eq $check.GetEntry($required)) { throw "Missing independent calibration/camera asset: $required" }
    }
    foreach ($required in @('mod_info/handsonthewheel/info.json', 'hotw/wheelCatalog.json', 'lua/common/hotw/wheelSelector.lua', 'hotw/arms_vehicle.dae', 'lua/common/hotw/supportLink.lua', 'lua/common/hotw/motionBlurMask.lua', 'ui/ui-vue/mods/hotw/CalibrationMain.vue', 'ui/ui-vue/mods/hotw/FeetCalibration.vue', 'lua/common/hotw/pedalSettings.lua', 'ui/ui-vue/mods/hotw/assets/bmc-logo.png')) {
      if ($null -eq $check.GetEntry($required)) { throw "Missing package entry: $required" }
    }
    foreach ($required in @('scripts/hotw/modScript.lua', 'lua/ge/extensions/hotw.lua', 'hotw/profiles.json', 'hotw/main.materials.json', 'lua/common/hotw/previewRenderer.lua', 'hotw/rigged/driver.dae', 'hotw/rigged/skeleton.json', 'hotw/rigged/grip.json', 'hotw/handsDefaults.json', 'lua/common/hotw/clipIK.lua', 'lua/common/hotw/wheelSettings.lua', 'hotw/rigged/fullbody.dae', 'hotw/fullbody.materials.json', 'lua/common/hotw/fullBodyRenderer.lua', 'lua/common/hotw/fullBodyRig.lua', 'lua/common/hotw/seatAnchor.lua', 'hotw/pedalContacts.json', 'hotw/rigged/feet.json', 'lua/common/hotw/pedalTargets.lua')) {
      if ($null -eq $check.GetEntry($required)) { throw "Missing package entry: $required" }
    }
    Write-Output "Verified $($check.Entries.Count) package entries."
  } finally { $check.Dispose() }
  # Publish the verified ZIP atomically, including when a preview maps the old file.
  if (Test-Path -LiteralPath $archivePath) {
    [IO.File]::Replace($temporaryPath, $archivePath, [System.Management.Automation.Language.NullString]::Value)
  } else {
    [IO.File]::Move($temporaryPath, $archivePath)
  }
} finally {
  if (Test-Path -LiteralPath $temporaryPath) { Remove-Item -LiteralPath $temporaryPath }
}
Get-FileHash -LiteralPath $archivePath -Algorithm SHA256
