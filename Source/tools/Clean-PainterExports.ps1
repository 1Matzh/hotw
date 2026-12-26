# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
param([Parameter(Mandatory=$true)][string]$PlanPath)
$ErrorActionPreference = 'Stop'
$taskWorkspace = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$plan = Get-Content -LiteralPath $PlanPath -Raw | ConvertFrom-Json
if ([IO.Path]::GetFullPath($plan.workspace) -ne $taskWorkspace) { throw 'Unexpected cleanup workspace' }
if ((Get-FileHash -LiteralPath $plan.verifiedFinal -Algorithm SHA256).Hash -ne $plan.finalSha256) { throw 'Final blend changed after validation' }
$allowedDirectoryTargets = @(
    'Source/assets/hotw_driver/substance-painter/mesh-maps',
    'Source/assets/hotw_driver/substance-painter/uv-guides',
    'Source/assets/hotw_driver/substance-painter/preview-standing',
    'Source/assets/hotw_driver/substance-painter/preview-driving',
    'Source/assets/hotw_driver/reference-panels',
    'temp/painter-integration'
) | ForEach-Object { [IO.Path]::GetFullPath((Join-Path $taskWorkspace $_)) }
$verified = @()
foreach ($entry in $plan.entries) {
    $target = (Resolve-Path -LiteralPath $entry.path).Path
    if (-not $target.StartsWith($taskWorkspace + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { throw "Target outside workspace: $target" }
    if ($plan.protected -contains $target) { throw "Protected source: $target" }
    $item = Get-Item -LiteralPath $target -Force
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "Linked cleanup target: $target" }
    if ($entry.directory) {
        if ($allowedDirectoryTargets -notcontains $target) { throw "Unexpected directory: $target" }
        $children = @(Get-ChildItem -LiteralPath $target -Recurse -Force)
        if (@($children | Where-Object { ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 }).Count) { throw "Linked child: $target" }
        $actualFiles = @($children | Where-Object { -not $_.PSIsContainer })
        if ($actualFiles.Count -ne @($entry.files).Count) { throw "Cleanup directory contents changed: $target" }
    }
    foreach ($file in $entry.files) {
        $resolvedFile = (Resolve-Path -LiteralPath $file.path).Path
        if ($plan.protected -contains $resolvedFile) { throw "Protected file: $resolvedFile" }
        if ((Get-FileHash -LiteralPath $resolvedFile -Algorithm SHA256).Hash -ne $file.sha256) { throw "File changed since cleanup plan: $resolvedFile" }
    }
    $verified += $target
}
# All absolute paths, directory inventories, source protections and hashes are
# checked before the first deletion. Remain in native PowerShell end-to-end.
foreach ($entry in $plan.entries) {
    if ($entry.directory) { Remove-Item -LiteralPath $entry.path -Recurse -Force }
    else { Remove-Item -LiteralPath $entry.path -Force }
}
$summary = [ordered]@{ removedBytes=$plan.plannedBytes; removedMiB=[math]::Round($plan.plannedBytes/1MB,2); removedTargets=$verified.Count; artistProjectPreserved=$true; finalBlend=$plan.verifiedFinal }
$reportPath = Join-Path ([IO.Path]::GetDirectoryName([string]$plan.verifiedFinal)) 'cleanup-report.json'
$summary | ConvertTo-Json | Set-Content -LiteralPath $reportPath -Encoding utf8
$summary | ConvertTo-Json
# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
