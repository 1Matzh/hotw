# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
param([string]$UserFolder, [switch]$Apply)
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$targets = [Collections.Generic.List[object]]::new()

function Add-Target([string]$Path, [string]$Root) {
  if (-not (Test-Path -LiteralPath $Path)) { return }
  $resolved = (Resolve-Path -LiteralPath $Path).Path
  $boundary = [IO.Path]::GetFullPath($Root).TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar
  if (-not $resolved.StartsWith($boundary, [StringComparison]::OrdinalIgnoreCase)) { throw "Cleanup target outside expected root: $resolved" }
  $item = Get-Item -LiteralPath $resolved -Force
  $ancestor = $item
  while ($ancestor -and $ancestor.FullName.StartsWith($boundary, [StringComparison]::OrdinalIgnoreCase)) {
    if ($ancestor.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Refusing linked cleanup target: $resolved" }
    if ($ancestor -is [IO.DirectoryInfo]) {
      if (Test-Path -LiteralPath (Join-Path $ancestor.FullName '.git')) { return }
      $ancestor = $ancestor.Parent
    } else { $ancestor = $ancestor.Directory }
  }
  if ($item.PSIsContainer -and (Get-ChildItem -LiteralPath $resolved -Recurse -Force -Filter '.git' | Select-Object -First 1)) { return }
  $files = if ($item.PSIsContainer) { @(Get-ChildItem -LiteralPath $resolved -Recurse -File -Force) } else { @($item) }
  if ($item.PSIsContainer -and (Get-ChildItem -LiteralPath $resolved -Recurse -Force | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint })) { throw "Refusing directory containing links: $resolved" }
  $targets.Add([pscustomobject]@{Path=$resolved;Directory=$item.PSIsContainer;Files=$files.Count;Bytes=($files | Measure-Object Length -Sum).Sum})
}

Get-ChildItem -LiteralPath (Join-Path $projectRoot 'Dist') -File -ErrorAction SilentlyContinue |
  Where-Object Name -Match '^(?:hotw|handsonthewheels?)(?:[-.].*-(?:test|video)\.zip|-(?:test|video)\.zip|\.build\.zip)$' |
  ForEach-Object { Add-Target $_.FullName $projectRoot }
Get-ChildItem -LiteralPath (Join-Path $projectRoot 'Source/backups') -File -ErrorAction SilentlyContinue |
  Where-Object { $_.Name -match '^(?:hotw|handsonthewheels?)[-.].*\.zip$' -and $_.Name -notmatch '-release\.zip$' } |
  ForEach-Object { Add-Target $_.FullName $projectRoot }
foreach ($folder in @('Source/references', 'Source/experiments')) {
  Get-ChildItem -LiteralPath (Join-Path $projectRoot $folder) -Recurse -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Extension -in @('.png', '.jpg', '.jpeg', '.log', '.blend1') } |
    ForEach-Object { Add-Target $_.FullName $projectRoot }
}
foreach ($relative in @('Source/experiments/ac_driver/arms_animated.glb', 'Source/references/hand-placement-comparison.html')) {
  Add-Target (Join-Path $projectRoot $relative) $projectRoot
}
Get-ChildItem -LiteralPath (Join-Path $projectRoot 'Source') -Recurse -Directory -Filter '__pycache__' |
  ForEach-Object { Add-Target $_.FullName $projectRoot }

if ($UserFolder) {
  if (Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue) { throw 'Close BeamNG.drive before cleaning its mod cache.' }
  $userRoot = (Resolve-Path -LiteralPath $UserFolder).Path
  if (-not (Test-Path -LiteralPath (Join-Path $userRoot 'mods')) -or -not (Test-Path -LiteralPath (Join-Path $userRoot 'settings'))) { throw 'UserFolder must be the active BeamNG user folder containing mods and settings.' }
  Get-ChildItem -LiteralPath (Join-Path $userRoot 'settings') -File |
    Where-Object Name -Match '^hotw_(?:calibration_|gizmo_|hand_mesh_|pose_|wheel_validation\.|render_diagnostics\.|rig_capabilities\.|sharp_test\.)' |
    ForEach-Object { Add-Target $_.FullName $userRoot }
  foreach ($relative in @('temp/hotw', 'temp/temp/hotw', 'temp/settings/hotw/rig-cache', 'settings/hotw/rig-cache')) {
    Add-Target (Join-Path $userRoot $relative) $userRoot
  }
}

$count = ($targets | Measure-Object Files -Sum).Sum
$bytes = ($targets | Measure-Object Bytes -Sum).Sum
if ($Apply) {
  foreach ($target in $targets) {
    if ($target.Directory) { Remove-Item -LiteralPath $target.Path -Recurse -Force }
    else { Remove-Item -LiteralPath $target.Path -Force }
  }
}
[pscustomobject]@{Applied=[bool]$Apply;Files=$count;MB=[math]::Round($bytes / 1MB, 2);Targets=$targets.Count}
if (-not $Apply) { Write-Output 'Preview only. Use -Apply to remove these generated files.' }
