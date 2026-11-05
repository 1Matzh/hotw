# Passenger pose and additive idle

Source: `Source/animations/HOTW_Passengers/HOTW_Passengers_Pose_and_Idle.blend`.
SHA-256: `93b307556070c0c8e0a57b56f3d5668a27447ba9b7653a8b97be0ac7ce364a4f`.

The first authored frame defines the passenger hand/finger pose. The 300-frame clip loops at 30 FPS (299 intervals). Local additive transforms use the same quaternion sampling as the driver's idle. Camera/straight-head aim is evaluated beneath the idle, then native head physics and eye gaze are applied. Chest animation propagates through the hierarchy; the authored arm compensation keeps the hands on the lap. Unanimated legs retain the exact driver rest matrices and never sample live pedals.

Every seat owns a separate simulation clock and phase offset. Pause holds the clip; replay seeks use replay time. Data and pose matrices are cached, and native writes are limited to changed joints. No driver animations or calibration files are replaced.

Validation: six evaluated Blender frame snapshots compared against Lua playback; exact loop and foot pose; independent seat clocks; pause/replay/camera layers; existing driver idle/head/eye and passenger lifecycle/occupancy/visibility tests. Native results: `idle-native.json`.
