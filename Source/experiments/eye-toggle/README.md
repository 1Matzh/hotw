# Eye animation setting

Added `animation.eyes`, enabled by default for existing preferences. The Character animation section uses the existing switch and passenger-link controls. Disabled eyes restore the authored local eye pose immediately, even while paused; head tracking, head physics and additive idle remain independent.

Validation:

- `test_eye_look.py`: all nine characters; camera/idle gaze, opt-out after active motion, neutral local transforms while paused, opt-in and protected body bones.
- `test_visibility_options.py`: default migration, invalid input, explicit opt-out and saved preference reload.
- `test_passengers.py`: passenger-only opt-out and master switch semantics.
- Lua syntax: all 50 production Lua files.
- Native BeamNG test: six combinations of master toggle, camera following and passenger link, with Ada as driver, front passenger and rear passenger. Native eye nodes, head physics and passenger idle remained available. Real Vue switches saved both settings and affected runtime eye states, including while paused. See `verified.json` and `interface.png`.
- Production package: 325 entries, no injected validation extension. The installed archive and development mirror match the production ZIP.

The first native setup retained an already configured RoboCop passenger (unweighted eye placeholders). The fixture now clears test seats before selecting Ada, without changing production passenger selection behavior. The harness restores the original archive and preferences after each run.
