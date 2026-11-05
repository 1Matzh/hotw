# Character appearance and head tracking review

Final build: v0.5.0 beta. Sideways camera aim is limited to 70 degrees in each direction. Idle and head physics remain independent layers.

Skin uses the classic v1 material shader with specular color 0.03, the original diffuse textures and normal strength 0.15. Skin still casts and receives shadows. PBR remains on eyes, clothing, armor and other surfaces. The material/color exporter supports this mixed layout and preserves the original definitions, so rebuilding or resetting a color cannot silently restore PBR skin.

Robocop gloves retain the revised neutral steel atlas and PBR material. Both glove surfaces have corrected smooth normals. Vertex positions, triangles, UVs, skin weights and the shared skeleton are unchanged.

Passenger option icons retain their appearance while another icon saves. Only the pending icon blocks repeated input, including the separate head-tilt row. Disabled master toggles still disable their passenger target.

## Validation

Native BeamNG comparison in the ETK 800 on Small Grid, with a fixed time of day and idle head motion held still: PBR, classic original, classic low specular, and a no-shadow diagnostic control. The final release uses classic low-specular skin with shadow casting enabled. The shadow-disabled diagnostic was not adopted.

Native camera aim reached +70 and -70 degrees. The real Vue controls passed four delayed-save checks: head physics, head visibility, straight-ahead mode and head tilt. Other icons retained their enabled state, color, opacity and SVG identity. Master toggles disabled/re-enabled their target correctly.

Automated checks passed for head look, head physics, all nine character rigs, glove normal invariants, mixed skin/PBR materials, color editing/reset, passengers, runtime packaging, source notices/syntax and browser navigation/layout.

The final normal ZIP was installed and hash verified. Test runs restored the original settings and archive before installation; no vehicle calibrations or other mods were changed. See validation.json for native evidence.
