# HOTW CPU / vehicle investigation — 2026-11-02

Native tests used the normal BeamNG installation and existing mod set, Small Grid, default driver, and unchanged graphics settings. The harness temporarily replaced only the installed HOTW ZIP and restored the original ZIP and captured settings after each run. No third-party archives or game assets were changed.

## CPU comparison

Twelve seconds per case, continuously changing steering, with native callbacks timed using `hptimer`. Allocation figures are positive heap deltas per HOTW render callback, an estimate rather than a complete allocation profiler. Nested callback measurements overlap and must not be added together. `LuaGC` comes from the engine's last-frame performance metrics. Runs are sequential, so results are not a guarantee for other hardware/maps.

| Case | HOTW callback mean, before → after | Allocation estimate, before → after | Engine LuaGC p99, before → after |
| --- | --- | --- | --- |
| Before editing | 2.353 → 1.288 ms | 300.8 → 64.7 KiB/frame | 5.644 → 0.953 ms |
| After cancel | 2.286 → 1.250 ms | 293.5 → 58.6 KiB/frame | 5.305 → 0.841 ms |
| After save | 2.129 → 1.350 ms | 295.8 → 63.9 KiB/frame | 5.138 → 1.204 ms |

The expensive path existed before opening the editor, not only after editing. Calibrated steering repeatedly solved neighboring animation frames and created matrices/tables. It now caches the finite set of source frames per calibration revision and reuses interpolation/normalization buffers. A changed calibration invalidates the cache. Snapshot callers retain independent output. Steering profile lookup also preserves the original wheel identity after paddle mesh splitting.

The two-second observer lease renewal sends a small command; no periodic full collection or asset rebuild was found there. A pause caused by manually invoking full collection does not by itself establish that a timer explicitly calls collection. Production code was not given GC tuning or forced collections.

## Native vehicle regression

The final contact run drove each vehicle for nine seconds. All five had zero missing-driver frames and no HOTW actor failures. Full results and logs are in `contacts/`.

| Vehicle/configuration | Distance | Shifter result |
| --- | ---: | --- |
| Jaguar F-Type `S M` | 187.7 m | Measured grip embedded in dashboard geometry, follows three cabin nodes |
| Jaguar F-Type `S` | 184.6 m | Same measured physical grip |
| BMW G20 `330i RWD` | 158.5 m | Existing physical knob node |
| Mercedes A-Class `stock_amg_LHD` | 195.2 m | Added measured prop-local grip offset |
| Mercedes GT `43` | 170.6 m | No usable declared lever; remains unavailable |

The Jaguar declares `jagftype15kene_shifter_A`, whose mesh is missing. Its native transform returned values near FLT_MAX, which reached IK and stopped the driver renderer. Invalid native positions are now rejected. The visible selector is a separate component within `jagftype15kene_dash`: 2319 vertices, bounds [-0.0189, 0.019179, 0.6347] to [0.0188, 0.076079, 0.7379]. Only its measured contact vector and physical reference names are shipped, not the vehicle geometry. The native marker screenshot confirms the contact on the upper handle. The fallback requires the containing mesh and expected prop declaration; missing/collapsed references return no target.

Mercedes GT has no declared shifter/gear selector binding. Its `gtishka_shifter_base_M` geometry is a thin plate, not a grip; the declared `gtishka_wiperstalk` mesh is also missing. No guessed gear target was introduced. This is a remaining model-specific limitation, not a claim of complete support for every installed BMW/Mercedes variant.

## Validation

Passed calibrated source/saved pose comparisons, cache invalidation/bounds and independent snapshots, workspace equivalence, vehicle switching, physical paddle movement, authored paddle/shift finger poses, heel-toe contact, sizes, shifter selection and invalid-transform regressions, replay shifts, runtime lifecycle and source syntax/notices. Packaged idle checks passed 81 cases. The idle test's separate Blender source-hash check could not run because the original `.blend` is absent; runtime idle checks ran with that one unavailable check omitted.

Test build: `Dist/hotw-optimization-test.zip`, SHA256 `E4FD82DEA041576A9B88882A3C4E1B1FB7930856AF577D5CBDE657FDD11D41A8`.
Published `Dist/hotw-0.4.1.zip` preserved, SHA256 `59B5B395DFA94ABFA49D4F4D85F2BF12003DA695E1505800DCC986899BD08EB9`.
