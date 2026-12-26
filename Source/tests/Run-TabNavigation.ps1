# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Contributions to HOTW are allowed under the HOTW Code Use and Contribution License.
# See LICENSE or the packaged hotw/code-license.txt for the full terms.
param([int]$TimeoutSeconds=280)
$ErrorActionPreference='Stop'
& (Join-Path $PSScriptRoot 'Run-UiGripValidation.ps1') -TimeoutSeconds $TimeoutSeconds
