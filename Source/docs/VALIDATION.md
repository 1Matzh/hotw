# Release validation

Build the standalone ZIP and optional Hub addon, then check that their contents match the current source and that the addon does not replace core runtime files.

```powershell
python Source/tests/test_runtime_package.py
python Source/tests/test_hub_addon_package.py
```

Use a separate BeamNG profile for in-game testing. Keep the stock game configuration or record any changes to resolution, anti-aliasing, and motion blur for reproducibility.

| Area | Checks |
| --- | --- |
| Character | Spawn, reset, switch cars and cameras, change character, toggle the mod, and check official occupant visibility |
| Calibration | Preview, cancel, reset, save, and reopen body, hand, and foot targets, including cars missing a target |
| Controls | Steer left and right, shift with lever and paddles, use pedals, hold and release the handbrake, and check the horn reach |
| Split screen | Verify each local driver's camera and character, shared vehicle calibration, and separate live selection |
| Rendering | Check the cockpit and near the shoulders, hands, and torso with motion blur enabled and disabled |
| Hub | Check the standalone installation and again with the optional addon installed |
| Language | Check the English default, a saved translation choice, and Automatic mode |

The `Source/tests/` directory contains focused builders and runners. Test builds belong in the local build or test area. The release package validator checks that the archive contains no test harness.
