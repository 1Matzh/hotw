# Superseded: 0.4.1 restoration withdrawn

The user confirmed that published 0.4.1 also shows the replay overlay in the current game. The per-frame visibility checks were removed again in favor of the prior event-based native occupancy policy. This directory records the unsuccessful rollback.

# Published 0.4.1 visibility policy restoration

Restored the driver alpha policy from published commit
`504a67a016d682719037793aa99e7e62cf0c540f` and applied the same cached,
per-presentation-frame alpha check to HOTW passenger seats. The local player
remains seated. No native geometry is deleted or replaced. Native occupants
are shown by the Official driver option; only dummies created by HOTW for that
option are removed on release. Other players are preserved.

`verified.json` and `verified-beamng.log` contain the completed 15-case native
test on the user's saved Italy replay: playing, pause/resume, seek, driver and
passenger cameras, native seat menu, official visibility, replay speeds and
mod disable. The test passed the alpha/state assertions. Lua unit tests also
cover repeated external alpha changes, cached seat reads and ownership.

**Visual limitation:** `playing.png` and `seat_menu_resumed.png` still show a
torso overlay. Zero mesh alpha reported by the engine does not establish a
visually clean replay. `aliases-verified.json` confirms the actual four native
head props and four torso flexmeshes report alpha zero, with no extra native
character aliases. This restoration must not be described as a verified visual
fix for the supplied replay.

An isolated test of the native `setMeshHidden` call terminated the test game.
That probe and the earlier geometry-removal probes were discarded and are not
included in production or the retained validation fixture.

The replay was opened read-only and retained unchanged:
`2026-11-06_18-14-35 italy.rpl`, 42144525 bytes,
SHA256 `85DF3FE91328F7FDD878D107D73E75FB744FDAB7BF716647824B2D9FF8A0B617`.
