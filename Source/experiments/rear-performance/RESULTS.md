# Rear passenger performance and head physics — 2026-11-05

Runtime changes: critically damped acceleration-based head physics for driver and passengers; no automatic native Bob occupants; cached passenger world transforms with 0.1 mm position and 1e-5 matrix tolerances. Skeletal idle, head/eye motion and moving-seat attachment still update each frame. Native simulation and render position setters are retained when a world transform changes.

## Verified native run

BeamNG.drive 0.40.4.0.296339 / Direct3D12, Ryzen 7 5700X3D, RTX 3070, 3440×1440. Smallgrid, stock LeGran and Autobello. Two rear passengers: RoboCop and Dummy Robot. Motion blur mask and head physics enabled. Global user settings and installed HOTW ZIP were restored after each harness run.

Passed: real left/right slalom in both cars, braking, 12 calls to the same switchCycleVehicle action used by Tab, camera switches, paused idle, native position/rotation matching calibrated seats, two visible passengers in the current car, at most four cached actors across two vehicles, and zero extra native Bob passengers.

| Case | FPS mean | LuaPre mean ms | LuaPre p95 ms | LuaPre max ms |
|---|---:|---:|---:|---:|
| legran_parked | 114.2 | 1.764 | 2.548 | 3.545 |
| legran_slalom | 104.6 | 2.111 | 3.197 | 12.936 |
| autobello_slalom | 99.0 | 2.378 | 3.585 | 7.422 |
| tab_1 | 95.1 | 1.845 | 2.755 | 3.370 |
| tab_2 | 102.4 | 1.996 | 2.827 | 5.441 |
| tab_3 | 96.2 | 1.845 | 2.583 | 4.935 |
| tab_4 | 102.8 | 1.989 | 2.928 | 3.673 |
| tab_5 | 96.2 | 1.857 | 2.844 | 5.511 |
| tab_6 | 104.4 | 1.865 | 2.683 | 3.417 |
| tab_7 | 95.7 | 1.921 | 2.918 | 5.305 |
| tab_8 | 109.7 | 1.949 | 2.659 | 3.393 |
| tab_9 | 96.3 | 1.823 | 2.717 | 5.256 |
| tab_10 | 110.0 | 1.854 | 2.636 | 3.462 |
| tab_11 | 95.6 | 1.826 | 2.615 | 5.148 |
| tab_12 | 108.7 | 1.842 | 2.530 | 3.442 |
| after_switches_free | 109.7 | 1.798 | 2.793 | 3.987 |
| after_switches_orbit | 109.4 | 1.873 | 2.740 | 5.923 |

Switch command synchronous time: 10.53–43.60 ms. This is **not** total time until the next rendered frame. The first 0.5 seconds after every switch are sampled separately in `summary.json`, including frame-time and LuaPre peaks.

## Limits and rejected experiments

The sustained ~38.8 ms LuaPre issue reported by the tester was not reproduced. These results do not establish a specific compatibility conflict or claim to fix that unreproduced case. No frame-rate gain is claimed from before/after runs with differing camera state or character complexity.

Earlier camera comparisons are provisional: switching the vehicle camera mode alone did not leave the global Free camera. The verified run explicitly calls setGameCamera() and records/asserts the actual camera. Free is recorded as free/free; restored Orbit as orbit with no global camera.

Temporarily calling disableCollision() on visual actors produced a large apparent FPS gain but interfered with visible rendering. That candidate was rejected and **is not present in the normal package**. Collision experiments are not valid performance gains.

An interactive graph inspection caused walking mode after the 17 measurements in `driving-camera-final.json`; its final in-vehicle assertion failed. It is superseded by the unattended successful `driving-verified.json` run. Engine screenshots omit the debug graph overlay; desktop inspection was used separately.

## Automated regressions

Passed head physics (coordinate frames, damping, limits, independent state, pause, teleport, 30/60/144 FPS), head look, passenger transforms and lifecycle, additive passenger animation, native occupant visibility preservation, legacy actor playback, full-body rig, driver idle and native occupant ownership tests. The new transform regression checks accumulated sub-threshold motion, quaternion sign equivalence, hide/show and continuing skeletal updates.

Normal archive SHA256: `04947fc2aded9f673d6088f768b18541563f9e71eccd33536717bfa0317c2683`. 326 entries, runtime files match source, no injected test extension.
