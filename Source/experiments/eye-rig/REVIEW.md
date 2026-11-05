# Shared eye rig validation

- Shared skeleton has 57 joints; original 55 joint identifiers and ordering retained.
- Ada, Brian, Bond and Rinoa use their existing eye geometry with fixed pivots and rotation-only gaze.
- Senna retains original face geometry, normals, UVs and skin weights. Both eye bones are unweighted and inactive, as requested.
- Helmeted and nonhuman characters retain two unweighted placeholder eye bones.
- Camera following uses the existing head-follow option; otherwise subtle idle gaze. Passenger gaze state is independent.
- Senna skin and hair use classic materials; other surfaces retain PBR.
- Offline checks: eye axes/translation/pause, inactive Senna weights, original geometry equivalence, idempotent Senna export, head physics, character skeletons, materials/colors, passengers and runtime packaging.

Native report: native-final.json (all nine characters and two passengers).
