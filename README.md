# Hands on the Wheel

Hands on the Wheel adds a configurable full-body driver to BeamNG.drive. The driver's hands and feet follow the steering wheel, pedals, shifter, handbrake, and horn. Open **Pause → Mods → HOTW Settings** to configure the mod.

The build generates `Dist/hotw-100.zip`. Use that filename for every BeamNG repository update. For a manual install, place the ZIP in the BeamNG user folder's `mods` directory. For the tested rendering setup, see [Motion blur by material](Source/docs/MOTION-BLUR-BY-MATERIAL.md).

## In-game settings

- **Body** adjusts position, rotation, scale, and arm posture.
- **Hands** adjusts each hand and its grip on supported controls.
- **Feet** adjusts each foot at the pedals and in its resting pose.
- **Character** controls the driver, passengers, appearance, visibility, and animation.
- **Settings** enables the mod and provides language, reach limits, and debug controls.

Enable **Editing mode** to use the position and rotation grids. Use **Apply** where shown to preview a slider change. **Save** writes the calibration, **Cancel** restores the previous values, and **Reset** loads the applicable defaults. With the menu open, **Q** and **E** switch tabs. On the tab bar, the arrow keys and **Home** or **End** also work.

In split screen, use the player selector below the tabs to edit that player's driver or vehicle. Character badges use the player colors from BeamNG. Vehicle calibrations are shared through the same vehicle and part keys used in single-player. HOTW and the connected Hub follow BeamNG's language by default. You can also choose a language in their respective settings.

## Characters and HOTW Hub

To build and install your own driver, follow [Create and test a local character](Source/docs/LOCAL-CHARACTERS.md).

The standard ZIP contains the **HOTW Driver** and runs independently. To add downloadable characters, install the current HOTW Hub addon next to the standard ZIP, restart BeamNG.drive, then open **Character → Download more characters**. The same window shows the download destination and lets you change it. The default is `hotw/characters/` in your BeamNG user folder. Select the recommended `settings/hotw/characters/` folder to keep your downloads with your user settings. Compatible local packages in the selected folder also work offline.

To treat a custom vehicle camera as first person, switch to it and select **Character → Animation → First-person cameras → Add current camera**. HOTW hides the driver's head in that view. With head anchoring on, HOTW also positions the camera at the driver's head and keeps its look controls. You can remove the camera from the list at any time. Enhanced Interior Camera and Dynamic Driver Camera are supported by default.

The HOTW Driver and compatible community submissions use the shared `hotw-humanoid-v4` skeleton. The nine catalog characters retain their authored skin weights on the HOTW motion skeleton. The catalog includes eight models by taikoro3 and Takumi by Zenkay and Neitancrost. Individual credits are shown in the character selector.

## Development

- `Source/mod/` contains the standalone runtime.
- `Source/addons/hotw-hub/` contains the optional addon, whose interface is built from `Source/tools/hub/`.
- `Source/assets/` and `Source/animations/` contain editable sources and authoring inputs.
- `Source/tests/` contains automated checks and BeamNG validation runners.

```powershell
# Refresh the package layout after editing material or texture references
python Source/tools/prepare_runtime_package.py

# Build the standalone mod and the optional addon
& Source/tools/Build.ps1
& Source/tools/Build-HubAddon.ps1

# Install the standalone ZIP with BeamNG.drive closed
& Source/tools/Install.ps1 -UserFolder 'PATH/TO/BeamNG.drive/current'

# Preview or apply generated-file cleanup
& Source/tools/Clean.ps1
& Source/tools/Clean.ps1 -Apply
```

See [Calibration and controls](Source/docs/CALIBRATION.md), [Characters and materials](Source/docs/CHARACTERS-AND-MATERIALS.md), [Runtime and packaging](Source/docs/RUNTIME-AND-PACKAGING.md), [Wheel catalog](Source/docs/WHEEL-CATALOG.md), and [Release validation](Source/docs/VALIDATION.md). To obtain a support report, run `extensions.hotw.writeRenderDiagnostics()` in the BeamNG GE Lua console.

## Contributing and license

You can fork HOTW on GitHub, build and test your changes locally, and submit a pull request. Describe the change, report how you tested it, and credit any third-party material you include.

The [HOTW license](LICENSE) permits contributions and personal gameplay. It restricts selling the mod, distributing independent builds, and reusing the covered code in other projects. The [HOTW Hub application code](Source/tools/hub/LICENSE) is separately licensed under MIT.

## Character removal requests

If you own a character included in the catalog and would like it removed, please contact [1Matzh on the BeamNG.drive forum](https://www.beamng.com/members/1matzh.835029/).
