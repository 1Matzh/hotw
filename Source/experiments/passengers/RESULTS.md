# Passenger development validation — 2026-11-04

Display version: v0.5.0 beta. Runtime archive: `Dist/hotw-0.5.0.zip`, 327 entries.
SHA-256: `36F93415612E1CF0E208DF3224768287100E60E0447A5C3E3FE9EAED2304E48A`.

## Behavior

The calibrated driver's origin and rotation are transferred between physical seat frames. Native vehicles keep their seat-occupant bindings and per-seat Bob head physics. HOTW creates placeholders only for native seats it owns, hides only those occupants' meshes, and preserves existing dummies, real players and user changes on cleanup.

For vehicles without native seat occupancy, installed seat flexbodies and their own node groups identify seats. Cabin-bound benches use their real mesh bounds. Seat/floor union bindings are filtered, decorative seat meshes are excluded and hidden seat meshes are ignored. Discovery is cached per vehicle context; mesh vertices are not scanned during animation. Legacy seats use independent inertial head physics and do not request native Bob occupants or modify third-party files.

Visibility and Animation live under Character. Passenger features require the main setting AND its passenger target. Turning a main switch off disables its passenger button visually and functionally without erasing the saved target; turning it on restores access. Eligibility badges remain independent of these option targets.

Passenger legs, ankles and shoes now use the original driver's base matrices exactly. Both the provisional leg IK and driver-derived foot-height fitting were removed. Pedal animation never repositions passenger legs. The provisional hands-on-lap pose remains until the passenger idle is authored.

## Checks completed

- Geometry and Lua tests: original leg matrices, rigid limb lengths, pose reconstruction, seat-frame transforms, LHD/RHD discovery, real rear bench bounds, stripped groups, hidden seats, eligibility, persistence and cleanup.
- Head/seat regressions: independent native bindings, legacy inertia that cannot borrow the driver's native head, suspended-seat transforms and unchanged driver calibration.
- Native interface: disabled/re-enabled passenger target with retained selection; compact layouts; native circular backgrounds; controller seat activation and no duplicated settings.
- Native ETK and Covet: original seat discovery, passenger creation/removal, exact base leg matrices, native Bob protection and cleanup. ETK driving verifies seat-relative positions and orientation.
- Source notices, Python/Lua syntax and package manifest validated.

Native UI evidence is summarized in `native-ui-summary.json`; `native-interface-result.json` retains the raw run, including the initial legacy motion test's overly strict terminal-speed assertion. Legacy motion is verified separately using a controlled initial velocity and displacement, so the test does not depend on third-party gearbox controls. The comparison uses each seat's physical frame, allowing independent seat flex.

## Blender

`Source/animations/HOTW_Passengers/HOTW_Passengers_Pose_and_Idle.blend` was left untouched (300 frames, 30 FPS). No passenger idle was reimported or generated in this revision.

## Final legacy motion result

All three modded vehicles passed: Jaguar F-Type (2 seats / 1 passenger, 4.42 m displacement), BMW M8 (4 seats / 3 passengers, 33.68 m), Mercedes W213 E63 configuration (4 seats / 3 passengers, 39.30 m). Every passenger retained exact driver base leg matrices; measured seat-relative position and orientation errors were zero at the sampled frames. Each used its own inertial head physics fallback. The W213 archive's default config points to a missing preset, so the test explicitly selects its included E63 configuration; no third-party files were changed.

Evidence: `native-legacy-result.json`, `native-ui-summary.json`, `native-legacy-motion.log`, and `Source/experiments/ui-grip/normal.log`. The harness restored the previous HOTW package and all snapshotted settings after each test. The verified regular package was installed separately afterward.
