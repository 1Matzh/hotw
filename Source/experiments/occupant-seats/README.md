# Native occupant and physical seat regression

BeamNG 0.40.4, Direct3D 12. Baseline reproduced the player-seat disappearance and ignored toggle on ETK 800, plus incorrect RHD driver selection and lateral displacement on Stagea.

The corrected build passed:
- ETK 800: native 73 kg dummy remains intact, hidden/show/hidden toggles.
- Player 0 entering FR: HOTW passenger remains visible; native seat and permissions retained; show/hide works.
- Passenger interior camera hides its own HOTW head while preserving the driver head.
- Disabling HOTW restores native occupants; re-enabling suppresses covered meshes again.
- Stagea: physical seat cages identify right-side driver; three passengers remain aligned over their actual seats, preserving explicit Body calibration.
- Stagea drives 72.88 m with steering in both directions and native shape transforms retained.
- Silvia Wang 808: correct right-side driver and left-side passenger placement.

Evidence: baseline.json, fixed.json, stagea-fixed.png, silvia-fixed.png. The harness restored the prior installed mod and user settings after validation. Production ZIP excludes the test extension. Unit regressions also cover other-player protection, arbitrary chassis rotations, late native meshes, unrelated meshes, rigid limbs, animation and inertial head physics.

## Native passenger registration follow-up

The earlier fix only replaced meshes of occupants already present. This follow-up restores owned native registrations for HOTW passengers so the native seat menu lists those seats as occupied, and Show official driver also displays their native Bob. Registration is independent of inertial HOTW head animation.

registration.json and registration-beamng.log: native integration passed with three occupied dummy passenger seats, hidden/shown/unlinked visibility, owned-seat removal, preserved manually modified 73 kg dummy, player 0 seat entry, interior camera, mod disable/re-enable, and Stagea/Silvia physical placement. Unit tests cover cached registration (including native-player and reserved seats), safe cleanup, pre-existing occupants and user changes. Legacy vehicles without native occupant support continue using physical seat geometry without fabricated native seats.

registration-driving.json: follow-up regression passed with RoboCop/Dummy rear passengers, LeGran and Autobello slalom, four Tab switches, Orbit/Free camera transitions, pause/resume and two native occupied rear seats. The extra driving fixture initially had an incorrect empty-front-seat assertion, then a syntax typo in that assertion; both were confined to the test script and corrected before this successful run.
