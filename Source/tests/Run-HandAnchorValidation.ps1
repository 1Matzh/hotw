param([string]$Variant='0.3.0')
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$userRoot='G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'
if (Get-Process -Name 'BeamNG.drive.x64','BeamNG.drive' -ErrorAction SilentlyContinue) { throw 'Close the game before validation.' }
$evidence=Join-Path $root ('Source/experiments/hand-anchor-'+$Variant+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $evidence -Force | Out-Null
$hotwArchives=@(Get-ChildItem -LiteralPath (Join-Path $userRoot 'mods') -File -Filter '*.zip' | Where-Object Name -Match '^(?:handsonthewheels?|hotw)(?:[-.]|$)')
if ($hotwArchives.Count -gt 1) { throw 'Multiple HOTW archives are installed; remove duplicates before validation.' }
$destination=if($hotwArchives.Count -eq 1){$hotwArchives[0].FullName}else{Join-Path $userRoot 'mods/handsonthewheel.zip'}
$backup=Join-Path $evidence 'original-mod.zip'
$hadArchive=Test-Path -LiteralPath $destination
if ($hadArchive) { Copy-Item -LiteralPath $destination -Destination $backup }
$snapshot=@{}
foreach ($view in @('body','hands','debug')) {
  $path=Join-Path $userRoot "settings/hotw_interface_$view.png"
  $snapshot[$path]=if(Test-Path -LiteralPath $path){[IO.File]::ReadAllBytes($path)}else{$null}
}
$migrationRoot=Join-Path $userRoot 'settings/hotw/migration-backup'
$migrationFiles=@{}
if (Test-Path -LiteralPath $migrationRoot) {
  foreach ($file in (Get-ChildItem -LiteralPath $migrationRoot -File)) { $migrationFiles[$file.FullName]=[IO.File]::ReadAllBytes($file.FullName) }
}
foreach ($relative in @('settings/settings.json','settings/game-settings.json','settings/postfxSettings.postfx','settings/hotw/wheels.json','settings/hotw/body.json','settings/hotw/hands.json','settings/hotw/feet.json','settings/hotw/interface.json','settings/hotw/pedals.json','settings/hotw/character.json','settings/hotw_render_diagnostics.json','settings/hotw_hand_anchor_result.json','settings/hotw_hand_anchor_request.json')) {
  $path=Join-Path $userRoot $relative
  $snapshot[$path]=if(Test-Path -LiteralPath $path){[IO.File]::ReadAllBytes($path)}else{$null}
}
$started=Get-Date
$game=$null
$result=$null
try {
  Copy-Item -LiteralPath (Join-Path $root 'Dist/handsonthewheel-hand-anchor-test.zip') -Destination $destination -Force
  @{expires=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()+600;variant=$Variant} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $userRoot 'settings/hotw_hand_anchor_request.json') -Encoding ASCII
  $game=Start-Process -FilePath 'G:/SteamLibrary/steamapps/common/BeamNG.drive/Bin64/BeamNG.drive.x64.exe' -WorkingDirectory 'G:/SteamLibrary/steamapps/common/BeamNG.drive' -WindowStyle Hidden -PassThru
  Write-Output "Validating hand/body anchoring $Variant (PID $($game.Id))"
  while (((Get-Date)-$started).TotalSeconds -lt 420 -and -not $game.HasExited) {
    Start-Sleep -Seconds 3
    $reportPath=Join-Path $userRoot 'settings/hotw_hand_anchor_result.json'
    if ((Test-Path -LiteralPath $reportPath) -and (Get-Item -LiteralPath $reportPath).LastWriteTime -gt $started) {
      try { $result=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json } catch { continue }
      if ($result.finished) { Copy-Item -LiteralPath $reportPath -Destination (Join-Path $evidence 'result.json');break }
    }
  }
} finally {
  if ($game -and -not $game.HasExited) {
    $null=$game.CloseMainWindow()
    if (-not $game.WaitForExit(15000)) { Stop-Process -Id $game.Id -Force;$game.WaitForExit() }
  }
  Copy-Item -LiteralPath (Join-Path $userRoot 'beamng.log') -Destination $evidence -ErrorAction SilentlyContinue
  foreach ($view in @('body','hands','debug')) {
    $path=Join-Path $userRoot "settings/hotw_interface_$view.png"
    if ((Test-Path -LiteralPath $path) -and (Get-Item -LiteralPath $path).LastWriteTime -gt $started) { Copy-Item -LiteralPath $path -Destination (Join-Path $evidence "$view.png") }
  }
  foreach ($path in $snapshot.Keys) {
    if ($null -ne $snapshot[$path]) { [IO.File]::WriteAllBytes($path,$snapshot[$path]) }
    elseif (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
  }
  if (Test-Path -LiteralPath $migrationRoot) {
    $checkedRoot=[IO.Path]::GetFullPath($migrationRoot)
    foreach ($file in (Get-ChildItem -LiteralPath $migrationRoot -File)) {
      if ($migrationFiles.ContainsKey($file.FullName)) { [IO.File]::WriteAllBytes($file.FullName,$migrationFiles[$file.FullName]) }
      elseif ($file.Name -match '^(wheels|pedals|feet-vehicle-keys)\.json(?:\.\d+\.json)?$') {
        if ($file.DirectoryName -ne $checkedRoot) { throw 'Unexpected migration backup location.' }
        Remove-Item -LiteralPath $file.FullName
      }
    }
  }
  if ($hadArchive) {
    Copy-Item -LiteralPath $backup -Destination $destination -Force
    if ((Get-FileHash -LiteralPath $backup).Hash -ne (Get-FileHash -LiteralPath $destination).Hash) { throw 'Original mod restore failed; backup retained.' }
    Remove-Item -LiteralPath $backup
  }
  elseif (Test-Path -LiteralPath $destination) { Remove-Item -LiteralPath $destination }
}
if (-not $result.success) { throw ('Hand/body regression failed: '+($result | ConvertTo-Json -Depth 4)) }
Write-Output ($result | ConvertTo-Json -Depth 4)
Write-Output "Evidence: $evidence"
