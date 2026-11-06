# Replay and camera native occupant visibility

BeamNG 0.40.4, Direct3D 12, ETK 800 with HOTW driver and three registered native passenger seats.

Baseline: switching Orbit/interior/Chase/Free reshowed native character meshes for one rendered frame, both live and in paused replay with forward/backward seeks.

Fix: a late onDrawDebug visibility pass runs after all onPreRender callbacks, using only cached meshes already covered by HOTW. No camera/occupant API hooks are replaced; no native seats, parts or other characters are removed.

Native validation passed 14 cases: five live camera cases; playing replay in Orbit and interior; five paused replay camera/seek cases; showing official occupants and hiding them again. Replay was recorded with the native occupants visible to test recorded visibility. All 1626 hidden frames remained hidden; all 132 shown frames remained visible. Temporary recording was removed. See baseline.json, fixed.json, fixed-beamng.log and fixed.png.

Unit regressions passed for late native resync, original alpha restoration, empty/foreign meshes, cleared bindings, native occupancy ownership, camera head visibility and independent visibility settings. Production ZIP has 326 entries and excludes the validation extension.
