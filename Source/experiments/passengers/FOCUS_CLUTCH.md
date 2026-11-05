# Current-vehicle passengers and clutch motion — 2026-11-04

Regular v0.5.0 beta runtime ZIP SHA-256: `FD35D8C384B731AE9A327E7DB3BEAE7C03E77801514C41CBE5B6F4D85ECA71DE` (327 entries).

Passenger choices now persist globally by seat role/row/column instead of vehicle model. A regular front passenger follows LHD/RHD placement. Missing seats do not invent passengers. When migrating an old file, the currently loaded car's prior selection is adopted once and the old vehicles map is dropped. Character eligibility, shared feature links and global rear height remain intact. Only the player's current vehicle draws HOTW passengers; inactive instances stay cached and hidden, without pose updates. Owned native Bob placeholders are released on leaving the car, while existing native occupants remain protected.

Pedal selection still reads the actual animated prop's data value. Brake selection and heel-and-toe react to that value, including controller-generated motion when exposed by the prop. Without brake input, lifting throttle does not send the right foot to the brake. A throttle cut while braking exits heel-and-toe toward brake-only, then returns when throttle resumes. Vehicles whose props use raw *_input signals continue following those props rather than a different processed signal.

The clutch contact now has a critically damped response in cabin space. It handles binary pedal motion without world-space vehicle lag, remains independent of brake/throttle, freezes on paused replay, resets on seek/rebind and bypasses this motion filter during calibration. Existing calibration easing and exact rig contact with the smoothed target are retained.

Unit/Lua regressions passed: global selection inheritance, active-vehicle-only visibility, old settings migration, saved rear height and native occupancy protection; clutch press/release/reversal at 30/60/144 FPS, zero-time hold, vehicle translation isolation and editor bypass. Full pedal-pose/extension and mask regressions passed, as did source notices and syntax checks.

Real BeamNG validation: two global passengers followed ETK -> newly spawned manual Covet -> newly spawned ETK -> original ETK. Exactly two actors were visible in the focused vehicle at every check; six cached actors shared one compiled character template. The prior vehicle's native passenger seats returned to their baseline occupancy. The driver leaving its own seat is intentionally excluded from passenger ownership comparisons.

Manual clutch press: 50 samples over about 0.45 s, total contact travel 80.61 mm, maximum measured per-sample step 6.97 mm. Release: 51 samples, 80.61 mm travel, maximum step 7.25 mm. Both included intermediate poses and retained rig toe contact with the smoothed target.

Evidence: `focus-clutch-result.json`, `focus-clutch-native.log`, `../ui-grip/normal.log`. The harness restored the prior installed package and all snapshotted settings after testing. The validated normal package is installed separately, without the test extension.
