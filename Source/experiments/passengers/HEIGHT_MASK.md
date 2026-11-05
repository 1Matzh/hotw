# Rear passenger height and motion mask — 2026-11-04

Regular v0.5.0 beta archive: 327 entries, SHA-256 `83A00569E6185B58D21470BC3EF553B992DB3C0C4326DD146B8960323AC3B4C9`.

Rear passenger height is a global field in the existing passenger settings. The native slider spans -30 to +30 cm with a zero default and explicit Apply. Only seat rows after the front row receive the offset along vehicle up. The character pose and model instances are preserved.

Motion-mask discovery now consumes visible HOTW passenger actors directly from their owner, including their live pose bounds. Hidden/removed actors are dropped from motion history. The depth shader supports 32 independent volumes; extremely large layouts conservatively combine overflow into the final volume. The existing three-pass pipeline, HDR floating-point capture, feather and road guard are unchanged. Shader revision 6 invalidates stale binaries.

Unit checks passed for height migration/persistence, rear-only movement, unchanged leg pose and model reuse; passenger mask targets with no visible driver; hidden/removed targets; existing native-occupant protection; source syntax/notices. Production feather HLSL also passed D3D11 WARP validation.

Native BeamNG checks passed for the actual slider and Apply control, compact layouts, controller seat activation, saved -12 cm, then -20 cm. Front and rear actor positions matched the expected origins (zero sampled error), with exact original leg matrices. The -20 cm value persisted when switching to Covet. Mask diagnostics reported three visible targets, including both rear passengers, at approximately 18 m/s with no shader/mask error. The rear-facing overlay and protected capture were visually reviewed: both rear helmets are protected and sharp. The attempted unprotected capture is not a valid comparison because its test camera stopped following the car; it is excluded from visual evidence.

Evidence: `height-mask-result.json`, `height-mask-native.log`, `../ui-grip/hotw_ui_grip_rear_mask_overlay.png`, `../ui-grip/hotw_ui_grip_rear_mask_protected.png`.

Paddle cache audit only: paddleMeshes writes `/temp/hotw/paddle-meshes/`; the DAE importer can mirror compiled files beneath `/temp/temp/hotw/paddle-meshes/`. rigCache has cleanup groups for rig, body, pedals and passengers but none for paddle meshes. These physical paths were absent in the closed-game filesystem snapshot, so the confirmation is based on code, not an inventory of the user's files. No paddle generation/cleanup code or paddle cache files were changed or deleted.

The native harness restored the installed package and snapshotted settings after testing. Installation of the validated regular ZIP is performed separately.
