param([string]$ArchiveName = 'handsonthewheel.zip')
$ErrorActionPreference = 'Stop'
if ($ArchiveName -ne [IO.Path]::GetFileName($ArchiveName) -or -not $ArchiveName.EndsWith('.zip')) { throw 'ArchiveName must be a ZIP filename.' }
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$projectRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$modRoot = Join-Path $projectRoot 'Source\mod'
$distRoot = Join-Path $projectRoot 'Dist'
$archivePath = Join-Path $distRoot $ArchiveName
$temporaryPath = Join-Path $distRoot 'handsonthewheel.build.zip'
New-Item -ItemType Directory -Path $distRoot -Force | Out-Null

# Validate JSON before replacing the previous build.
Get-ChildItem -LiteralPath $modRoot -Recurse -Filter '*.json' | ForEach-Object {
  Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8 | ConvertFrom-Json | Out-Null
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
    foreach ($required in @('mod_info/handsonthewheel/info.json', 'hotw/wheelCatalog.json', 'lua/common/hotw/wheelSelector.lua', 'hotw/arms_vehicle.dae', 'lua/common/hotw/supportLink.lua', 'lua/common/hotw/motionBlurWarning.lua', 'ui/ui-vue/mods/hotw/CalibrationMain.vue', 'ui/ui-vue/mods/hotw/assets/bmc-logo.png')) {
      if ($null -eq $check.GetEntry($required)) { throw "Missing package entry: $required" }
    }
    foreach ($required in @('scripts/hotw/modScript.lua', 'lua/ge/extensions/hotw.lua', 'hotw/profiles.json', 'hotw/arms_neutral.dae', 'hotw/model.json', 'hotw/main.materials.json', 'lua/common/hotw/previewRenderer.lua', 'hotw/rigged/driver.dae', 'hotw/rigged/skeleton.json', 'hotw/rigged/grip.json', 'hotw/wheelDefaults.json', 'lua/common/hotw/clipIK.lua', 'lua/common/hotw/wheelSettings.lua', 'ui/ui-vue/mods/hotw/Calibration.vue')) {
      if ($null -eq $check.GetEntry($required)) { throw "Missing package entry: $required" }
    }
    Write-Output "Verified $($check.Entries.Count) package entries."
  } finally { $check.Dispose() }
  [IO.File]::Copy($temporaryPath, $archivePath, $true)
} finally {
  if (Test-Path -LiteralPath $temporaryPath) { Remove-Item -LiteralPath $temporaryPath }
}
Get-FileHash -LiteralPath $archivePath -Algorithm SHA256
