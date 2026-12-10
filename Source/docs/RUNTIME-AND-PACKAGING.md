# Runtime and packaging

HOTW uses the vehicle seat and controls as reference points for a separately rendered, animated character. In BeamNG.drive 0.40, native first-person cameras can be named `occupant.<seatId>`. They use the interior visibility rules alongside the standard driver camera. The mod hides the relevant official occupant meshes while it displays its own driver. Disabling the mod restores the official occupants, which can require reloading the vehicle.

Split-screen players use separate live rigs and editor contexts. Selecting a player targets that context without changing the shared keys used to store vehicle or part calibrations.

## Cache

The rig importer uses the mod's private `temp/hotw/` area for working copies and compiled assets. The runtime animates the loaded shapes in memory. Character color output lives in `temp/hotw/appearance/` and is recreated from the saved color settings when needed. Personal settings are stored under `settings/hotw/`.

Run `Source/tools/Clean.ps1` for a dry run and add `-Apply` to remove matched generated files. To include private HOTW game caches, pass `-UserFolder` with the active BeamNG user directory while the game is closed. Keep editable models, authoring inputs, saved calibrations, and the distribution ZIPs separate from generated validation output.

## Release layout

`Source/package-files.txt` lists the runtime source files. `Source/package-layout.json` records material overrides, source hashes, and unused texture exclusions. Regenerate the layout after editing material or texture references.

```powershell
python Source/tools/prepare_runtime_package.py
& Source/tools/Build.ps1
& Source/tools/Build-HubAddon.ps1
```

The standard build writes `Dist/hotw-100.zip` and its SHA-256 checksum. Keep this ZIP name for every BeamNG repository upload. Release versions are tracked in the mod metadata, Lua runtime, and menu. The ZIP packages only the default character and leaves `mod_info` to the BeamNG repository. To include the local Mod Manager name, description, and icon in a test build, use `Build.ps1 -ArchiveName hotw-local.zip -IncludeLocalMetadata`. Use `Build.ps1 -ArchiveName hotw-bundled-test.zip -BundleCharacters` for a local all-character build. The optional Hub addon has its own build and carries the local catalog connection. The main ZIP includes neither that connection nor the download implementation.
