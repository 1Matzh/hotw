# Electric selectors and occupied passenger cameras

The shift observer originally searched only gearbox-category devices. Direct-drive electric cars such as the eSBR expose electricMotor devices in the engine category. If no supported gearbox exists, HOTW now binds an electric motor and uses the existing P/R/N/D lever transaction path. Discovery remains cached. Ordinary gearboxes retain priority; motor RPM and regeneration changes do not produce gestures.

The native unseated-player mode exposes every occupant camera. HOTW now filters only the native occupant camera instances for the managed vehicle: driver always available, passenger views available with HOTW occupants (or another real participant), empty seats hidden. Removing the currently viewed passenger returns to the driver. Previous camera flags/native seated-camera behavior are restored on release. Unchanged updates do not emit UI notifications.

Native validation, BeamNG 0.40.4 Direct3D12: verified.json and verified-beamng.log. eSBR 800 (sbr/electric_800), Vivace electric (vivace/vivace_E), Aurata CVT (utv/base). All 15 actual selector changes N/D/R/P/N generated exactly one lever gesture reaching its live target and returning to the wheel. All three driving windows moved the car without extra selector events. Six camera cases passed: empty SBR, empty Vivace, front passenger, removal while viewing its camera, rear passengers only, empty Aurata.

Unit validation passed for electric selector observation, equal-index P/N, reset/lease, gearbox priority, six powertrain paths through the replay codec, existing clutch/manual/sequential/paddle/CVT behavior, occupied-camera filtering/removal/native restoration and passenger lifecycle. Motion blur mask stayed enabled during this native test.

Production ZIP: 325 entries, no validation extension. User settings and the prior installed package were restored by the native harness before final installation.
