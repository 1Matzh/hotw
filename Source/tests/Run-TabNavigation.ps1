# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
param([int]$TimeoutSeconds=280)
$ErrorActionPreference='Stop'
& (Join-Path $PSScriptRoot 'Run-UiGripValidation.ps1') -TimeoutSeconds $TimeoutSeconds
