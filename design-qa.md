# Hands on the Wheel Interface Design QA

## Evidence

- Source visual truth: `C:\Users\mathe\AppData\Local\Temp\codex-clipboard-f0fbfff9-735e-471e-a591-4b57d6260ab3.png` (692 x 1242) and `C:\Users\mathe\AppData\Local\Temp\codex-clipboard-ec92a03a-5282-46ea-b6d7-1b244903a7b5.png` (684 x 1216). These are style/layout references from two other BeamNG mods, not exact content mocks.
- Behavioral source evidence: `C:\Users\mathe\Downloads\Screenshot_1.png` and `C:\Users\mathe\Downloads\Screenshot_2.png`, showing the stretched shoulder/elbow problem.
- Rendered implementation: `G:\SteamLibrary\steamapps\userfolder\BeamNG.drive\current\settings\hotw_calibration_hands.png`, `hotw_calibration_arms.png`, and `hotw_calibration_debug.png`.
- Implementation viewport: 3440 x 1440 physical/CSS pixels, BeamNG.drive 0.39.4 pause menu, driver camera, Mods tab. Tested states: Hands, Arms, Debug enabled, visibility toggled, and unsaved live adjustments.
- Density normalization: source images and the 3440 x 1440 captures were inspected together with proportional fit scaling; original-resolution implementation captures were also inspected. No pixel-exact normalization was applied because the supplied images define visual language rather than the same viewport/content state.

## Full-view comparison evidence

The implementation preserves the reference hierarchy: mod title/subtitle, horizontal submenus at the top, orange active underline, section dividers, icon-led setting rows, and content below the submenu. Hands retains the two-dimensional grid and adjacent depth slider. Arms adds visibility, whole-mesh alignment, natural-elbow correction, and bend strength. Debug exposes the IK skeleton, targets, technical values, and wheel reference.

No P0, P1, or P2 layout mismatch remains for the stated target. The implementation is deliberately denser than the standalone reference because it lives inside the game's pause-menu card and leaves the vehicle view visible.

## Focused region comparison evidence

A separate crop was not needed. The original 3440 x 1440 captures make the native tab icons, selectors, switches, grid point, axis readouts, elbow slider, and debug helpers legible. The game integration report recorded a 341 x 341 CSS-pixel grid, confirming that the primary editor is not collapsed or clipped.

## Required fidelity surfaces

- Fonts and typography: native BeamNG.drive component typography is used for controls and navigation; the title/section hierarchy follows the reference and no truncation was observed.
- Spacing and layout rhythm: the reference hierarchy is preserved with BeamNG's denser card spacing. Submenu changes reset the scroll position so the mod title and tabs remain discoverable.
- Colors and visual tokens: native BeamNG.drive orange, gray, surface, focus, and semantic button tokens replace the reference's custom theme. Decorative gradients and glow effects were intentionally omitted.
- Image quality and asset fidelity: no generated or approximate icon artwork is used in the production component. All visible UI icons come from BeamNG.drive's native icon set. The grid is a functional control, not a decorative image asset.
- Copy and content: Hands, Arms, and Debug labels are concise, player-facing controls appear before technical options, and descriptions explain the consequence of each setting.

## Interaction and runtime verification

- Opened through the real BeamNG.drive pause menu and Mods rail.
- Dragged the hand grid through 12 pointer updates; the native actor recorded 12 pose updates, zero mesh uploads, and no actor recreation.
- Verified corrected lateral direction and upward depth control in the game state.
- Dragged the arm-alignment grid; the actor transform changed without recreating the actor.
- Hid and restored the sleeve mesh with native `setMeshHidden`; runtime diagnostics confirmed support and the applied visibility state.
- Enabled Debug and rendered the IK bones, targets, coordinate labels, and optional wheel references in the driver camera.
- Closed the real pause menu with unsaved changes; the previous placement was restored and the panel was removed.
- Reopened the menu and editor successfully.
- Checked the game log after the run: no `parentNode`, `nextSibling`, `emitsOptions`, `glyph`, unhandled promise, `TypeError`, or `ReferenceError` failures.

## Findings

- No actionable P0/P1/P2 findings.

## Comparison history

- Earlier P1: the Mods rail button had no valid icon, causing the native icon renderer to dereference a null glyph and corrupt Vue teardown. Fixed by registering `steeringWheelCommon`; the post-fix game log is clean.
- Earlier P1: the grid drag locked to one axis. Fixed by updating both mapped axes during one gesture; the in-game integration test records non-zero deltas on both axes.
- Earlier P2: the interface imitated the reference's custom styling. Fixed by replacing production controls and icons with native BeamNG.drive components and tokens. The post-fix game capture shows the standard pause-menu language.
- This iteration P2: the selected submenu used a full orange fill and generic `view` glyphs resolved to a speaker icon. Fixed with the reference-style orange underline plus native `person`, `bug`, `eyeOutlineOpened`, `nodes`, `code`, and camera icons. Post-fix evidence is in the 09:01 Hands/Arms game captures.
- This iteration P2: changing submenus could retain a lower scroll offset and obscure the mod title. Fixed by resetting the containing BeamNG scroll surfaces on submenu changes; all final Hands/Arms captures start at the title.

## Follow-up polish

- P3: consider a sticky action footer if future settings make the Arms page substantially taller. Current BeamNG scrolling remains usable.

## Implementation checklist

- [x] Native BeamNG.drive controls and iconography
- [x] Reference layout hierarchy retained
- [x] Two-axis grid and side depth control
- [x] Main title with Hands, Arms, and Debug submenus
- [x] Arm mesh position/rotation, natural elbow correction, and bend control
- [x] Independent hand/arm visibility and technical debug overlays
- [x] Live hand and arm updates without per-pointer respawn/rebuild
- [x] Save/Cancel lifecycle and stale callback protection
- [x] Close/reopen without Vue teardown errors
- [x] In-game visual and interaction verification

final result: passed
