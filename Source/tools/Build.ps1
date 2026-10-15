param([string]$ArchiveName = 'handsonthewheel.zip')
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
$temporaryPath = Join-Path $distRoot 'handsonthewheel.build.zip'
New-Item -ItemType Directory -Path $distRoot -Force | Out-Null

# Validate JSON before replacing the previous build.
Get-ChildItem -LiteralPath $modRoot -Recurse -Filter '*.json' | ForEach-Object {
  Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8 | ConvertFrom-Json | Out-Null
}
$skinCatalog = Get-Content -LiteralPath (Join-Path $modRoot 'hotw/skins.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if ($skinCatalog.schema -ne 1 -or -not $skinCatalog.skins -or -not ($skinCatalog.skins | Where-Object id -EQ 'default')) { throw 'Invalid driver skin catalog.' }
foreach ($skin in $skinCatalog.skins) {
  foreach ($field in @('model','meshes','feet','materials','thumbnail')) {
    $entry = $skin.$field.TrimStart('/')
    if ($entry.Contains('..') -or $entry.Contains('\') -or $entry -notin $manifest) { throw "Missing packaged skin asset: $entry" }
  }
}
try {
  $zip = [IO.Compression.ZipFile]::Open($temporaryPath, [IO.Compression.ZipArchiveMode]::Create)
  try {
    foreach ($file in (Get-ChildItem -LiteralPath $modRoot -Recurse -File | Sort-Object FullName)) {
      $entryName = $file.FullName.Substring($modRoot.Length + 1).Replace('\', '/')
      [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $file.FullName, $entryName) | Out-Null
    }
  } finally { $zip.Dispose() }
  $check = [IO.Compression.ZipFile]::OpenRead($temporaryPath)
  try {
    foreach ($required in @('hotw/skins.json','lua/common/hotw/skins.lua','ui/ui-vue/mods/hotw/CharacterPanel.vue')) {
      if ($null -eq $check.GetEntry($required)) { throw "Missing character selection asset: $required" }
    }
    if ($null -eq $check.GetEntry('hotw/pedalDefaults.json')) { throw 'Missing approved default foot poses.' }
    foreach ($required in @('mod_info/handsonthewheel/info.json', 'hotw/wheelCatalog.json', 'lua/common/hotw/wheelSelector.lua', 'hotw/arms_vehicle.dae', 'lua/common/hotw/supportLink.lua', 'lua/common/hotw/motionBlurWarning.lua', 'ui/ui-vue/mods/hotw/CalibrationMain.vue', 'ui/ui-vue/mods/hotw/FeetCalibration.vue', 'lua/common/hotw/pedalSettings.lua', 'ui/ui-vue/mods/hotw/assets/bmc-logo.png')) {
      if ($null -eq $check.GetEntry($required)) { throw "Missing package entry: $required" }
    }
    foreach ($required in @('scripts/hotw/modScript.lua', 'lua/ge/extensions/hotw.lua', 'hotw/profiles.json', 'hotw/main.materials.json', 'lua/common/hotw/previewRenderer.lua', 'hotw/rigged/driver.dae', 'hotw/rigged/skeleton.json', 'hotw/rigged/grip.json', 'hotw/wheelDefaults.json', 'lua/common/hotw/clipIK.lua', 'lua/common/hotw/wheelSettings.lua', 'hotw/rigged/fullbody.dae', 'hotw/fullbody.materials.json', 'lua/common/hotw/fullBodyRenderer.lua', 'lua/common/hotw/fullBodyRig.lua', 'lua/common/hotw/seatAnchor.lua', 'hotw/pedalContacts.json', 'hotw/rigged/feet.json', 'lua/common/hotw/pedalTargets.lua')) {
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
