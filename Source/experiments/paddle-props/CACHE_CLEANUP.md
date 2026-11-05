# Paddle cache cleanup

The two dedicated cache folders are cleaned on mission end and HOTW unload. Starting HOTW outside a mission also removes stale generations. Tab, vehicle resets and an in-mission reload keep loaded paddle sources available.

Ownership requires an exact current-catalog basename with `.dae`, `.cdae`, `.dae.asset.json` or `.cdae.asset.json` in one of the two flat HOTW paddle folders. Unknown assets, backups, nested files, generic material metadata and other folders are excluded. Only empty owned folders may be pruned. The in-memory mesh cache is invalidated so the next preparation rebuilds its files.

Tests: 100 mocked cleanup cycles with unrelated/backup/traversal/vehicle paths protected. Native ETK 800 -> Scintilla -> ETK 800 confirmed independent 6 mm paddle movement, mission-end removal in both folders, an unknown file retained, and successful regeneration. Old files already present in the user's cache were also cleared. Both physical paddle cache folders were empty after validation.

The revised release notes must describe controller/passenger/paddle support as additions relative to published 0.4.1 beta, not development-stage fixes.
