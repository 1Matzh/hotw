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
    $ancestor = if ($ancestor.PSIsContainer) { $ancestor.Parent } else { $ancestor.Directory }
  }
  $files = if ($item.PSIsContainer) { @(Get-ChildItem -LiteralPath $resolved -Recurse -File -Force) } else { @($item) }
  if ($item.PSIsContainer -and (Get-ChildItem -LiteralPath $resolved -Recurse -Force | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint })) { throw "Refusing directory containing links: $resolved" }
  $targets.Add([pscustomobject]@{Path=$resolved;Directory=$item.PSIsContainer;Files=$files.Count;Bytes=($files | Measure-Object Length -Sum).Sum})
}

foreach ($prefix in @('handsonthewheel', 'handsonthewheels')) {
  foreach ($suffix in @('-pose-test.zip', '-calibration-test.zip', '-wheel-test.zip', '-bug-test.zip', '.build.zip')) {
    Add-Target (Join-Path $projectRoot "Dist/$prefix$suffix") $projectRoot
  }
}
Get-ChildItem -LiteralPath (Join-Path $projectRoot 'Source/backups') -File -ErrorAction SilentlyContinue |
  Where-Object Name -Match '^handsonthewheels?-\d{8}-\d{6}-\d{3}\.zip$' |
  ForEach-Object { Add-Target $_.FullName $projectRoot }
foreach ($folder in @('Source/references', 'Source/experiments/ac_driver')) {
  Get-ChildItem -LiteralPath (Join-Path $projectRoot $folder) -Recurse -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Extension -in @('.png', '.blend1') } |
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
