# Controller navigation and head physics — 2026-11-03

The interface retains the original open sections and category shortcuts.
All vehicles retain the original open steering grip. Authored paddle and
wheel-to-lever animations remain included.

Final normal BeamNG installation run, `normal-result.json`: success.

- Ten UI components compiled with the game's runtime compiler.
- LT/RT use native subtab events and trigger bindings; holding a trigger advances
  once, and values below the threshold do not change tabs.
- LT/RT can leave an active native slider. LB reaches the game's main categories.
- Q/E continue to work, including after closing and reopening the menu.
- Horizontal slider adjustment followed by vertical analog menu navigation passes.
- Body, hand and foot grids: enter, two-axis movement, neutral release, direction
  reversal, D-pad release, deadzone and Back all pass. Moving focus to the depth
  slider exits the grid without stealing focus back.
- Native vertical depth sliders and the controller color disc pass.
- Character focus matches mouse hover, without the global focus-frame overlay
  or the extra HOTW outline. The applied character retains its selected marker.
- Editing exit protection and widths 280, 320, 360 and 480 px pass.
- Scintilla D → M → D retains the open grip and actor build counter 1.

Head physics is enabled by default and can be disabled in Body > Animation.
It retargets the driver's native occupant node rotation onto the neck/head,
layered with camera aim and idle. Calibration suspends the physical motion.
Vehicles without native occupant nodes use an inertial acceleration response.

Native Bolide test: a physical impulse to the original head node produced a
rotation change of 0.39976 in matrix coefficients. The rendered head transform
matched the solved pose to 0.00001614 m. No HOTW fatal/actor errors were found.
`test_head_physics.py` covers 36 arbitrary body/vehicle/head rotations, rigid neck
attachment, unchanged limbs, disable/editing, legacy fallback at 30/60/144 FPS,
pause, teleport and settings migration. Head-look and live-pose cache regressions
also pass; the cached pose test remains at 7.92 KiB/frame.

Controller inputs were generated through BeamNG's native UI event service.
No physical controller bindings were reported, so hardware-specific icons and
physical thumbstick/trigger behavior were not validated by this automated run.
The LT/RT mapping was checked against the installed game's xidevice input map.

Validation replaces only the installed HOTW ZIP and restores the settings it
changes. The verified normal development ZIP contains 319 runtime entries and
no test hooks. It was installed as mods/gameplay/hotw-0.4.1.zip in the normal
userfolder. Test ZIPs, backup ZIP and game-folder test images/report were removed.
The published Dist/hotw-0.4.1.zip remains unchanged.

Installed package SHA256:
741C3465C2A9C95307713A3D81F48B13DF0F78FD2371F266CDF9BDD69F5144DD

## 0.5.0 interface validation and installation

The latest normal-game run in normal-result.json passed. Selectors, switches,
sliders and buttons use one internal 2 px orange outline for hover and focus.
Disabled controls and nested select arrows are excluded. Native select, switch
and footer-button highlights passed; the screenshot is hotw_ui_grip_options.png.
Mouse hover and matching focus styles also passed in the browser validation.
The UI and package metadata both report 0.5.0.

This run detected gamepad0 and verified the game's LT/RT binding glyphs.
Input actions were generated through the native UI event service; physical
thumbstick/button presses were not performed by the automated test.
Navigation, reopen, editing protection, grids, colors and responsive widths
280/320/360/480 passed. Existing head-physics checks also passed.

The validated 319-entry package is installed as mods/gameplay/hotw-0.5.0.zip.
Only the previous installed HOTW ZIP was removed. User settings were restored
by the harness. Test packages and game-folder test images/report were removed.
Dist/hotw-development.zip is byte-identical to the new package; the published
Dist/hotw-0.4.1.zip remains unchanged.

Latest installed SHA256:
2C7712633C7936F87F38BFF95E764F5A4076BC21DA02FD9D3CEB64204797F964

## 0.5.0 focus style revision

Supersedes the internal outline described above. Top tabs and category shortcuts
retain their existing mouse-hover/background treatment for controller focus.
Native BngButton, BngSelect, BngSwitch and BngSlider focus frames are no longer
suppressed. The custom internal outline was removed; nested select arrow buttons
and non-control surfaces retain suppression to avoid duplicate frames.

Browser validation passed, including matching mouse/controller tab styles.
Normal BeamNG validation passed: tabHoverStyle, native spaced 2 px focus frames
on select/switch/Cancel, navigation, editing, responsive layouts and existing
regressions. The first run used DOM focus, which does not request controller
highlight in BeamNG; the final run uses the game's uiNavFocus.setFocus API.
No runtime changes were needed for that test-harness correction.

Installed and development package SHA256:
6958172BAAAAD624C36E78C15AF28853CCFD576A5B158A30779D860347FC4A96
Only the HOTW package was replaced; settings were restored and temporary test
packages and game-folder screenshots/report were removed.
