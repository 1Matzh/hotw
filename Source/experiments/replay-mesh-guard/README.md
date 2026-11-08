# Superseded investigation � visual regression remains

The conclusions below were based on mesh-alpha state and did not establish a visual fix. The user reproduced the same replay overlay with published 0.4.1 on the current game build. Per-frame alpha suppression was therefore withdrawn. Retained only as historical diagnostic evidence.

# Native occupant meshes returning during replay

BeamNG replays restore recorded head/torso mesh alpha while playback advances. Native seat occupancy can remain empty, and render-view exclusions applied on camera/seek events do not prevent this. A paused-only visual check missed the moving-playback regression.

`passengerOccupants.replayFrame()` runs from HOTW's late `onDrawDebug` hook, after pre-render seat synchronization. It is inactive outside playback. During playback it visits only cached native head/torso meshes belonging to seats that HOTW is suppressing, checks alpha and resets it only when positive. It does not scan seat layouts, allocate per-frame tables, create occupants or replace BeamNG functions. Player-owned and explicitly shown official occupants are excluded.

Native regression uses a fresh Sunburst (`sunburst2`) recording with the Original Driver, three Ada passengers and recorded official occupants. The fixture temporarily bypasses only the new guard for its two baseline cases, then exercises the normal production hook. It covers playing/paused replay, resume, seek, driver/passenger cameras, the native Seats screen's session APIs, official display on/off and 0.5x/2x playback. Baseline/fixed and Seats-session screenshots accompany `verified.json`.

The first completed run reproduced visible official meshes on all 135 playing baseline frames. With the guard enabled, none leaked over 1,670 sampled hidden frames. Explicit official display remained visible. The guard's measured mean cost was 0.009–0.019 ms per frame in this run; this is a local timing measurement, not a general FPS guarantee.

The final run passed all 15 cases plus live-state/official-display/local-seat restoration checks after replay exit and HOTW disable. The playing baseline leaked on 138/138 frames despite all four native seats being empty. With the guard active, 1,697 hidden frames had no visible native meshes, and every native seat remained empty. Explicit official display occupied four seats and remained visible on 141/141 frames. Mean guard cost across hidden cases was 0.0095–0.0189 ms/frame.

The published 0.4.1 commit (`504a67a016d682719037793aa99e7e62cf0c540f`) used per-frame `getMeshAlpha`/`setMeshAlpha` in `officialDriver.update`. The later empty-seat/event-only implementation removed that safeguard. This is a regression in the replacement visibility policy, rather than a requirement to retain hidden native occupants for passengers.

Unit tests: `test_passenger_visibility.py`, `test_passenger_occupants.py`, `test_occupant_cameras.py`. All 50 production Lua files pass syntax validation. Native tests preserve the user's installed ZIP/preferences and do not open or modify the user's existing replay; only the recording created by the fixture is removed.
