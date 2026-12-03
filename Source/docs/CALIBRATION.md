# Calibration and controls

Open **Pause → Mods → HOTW Settings** and select the active vehicle. In split screen, select a player below the main tabs before editing. A player's character choice is independent. A saved vehicle calibration is reusable wherever the same vehicle or part is used.

## Body, hands, and feet

**Body** changes the position, rotation, and scale of the driver relative to the seat. It also controls arm posture. Hand and foot scales are independent of body scale. Adjust seat and body placement before changing contact offsets.

**Hands** calibrates the wheel and the supported shifter, handbrake, and horn targets. The grid and depth control move the contact. The rotation controls set hand or grip orientation. If a vehicle lacks the selected target, the editor reports that state and keeps the session actions available. The included wheel catalog maps several vehicles and trim levels to the same underlying steering mesh.

**Feet** calibrates pedal targets and each foot's resting pose. The left foot can rest on vehicles without a clutch. The right foot can move between accelerator and brake. The default pedal setup for the HOTW Driver was calibrated on the Hirochi SBR4 RWD Base manual and is applied through each vehicle's own pedal transforms.

## Changing the vehicle point

Turn on **Editing mode** in **Hands** or **Feet**, select the control, and use **Change target** in the editor footer. On the steering wheel, **Editing hand** selects which hand's wheel reference changes. The other hand keeps its own reference. For foot editing, the selected pedal identifies the reference to change. The list and markers show the origins of animated props while the picker is open. The active selection is highlighted, and the vehicle keeps its normal appearance. A previously saved node binding remains active and appears as **Saved** until another reference is chosen.

The editor's **Save** commits the reference along with the other edits for the vehicle. **Cancel** discards pending references and pose adjustments. Choose **Automatic** and save to return to automatic detection. Gear lever, handbrake, horn, and pedal offsets are stored by reference. The control's input remains the same, so a brake binding can use the movement of a different prop while still responding to the brake input. A saved reference that is absent from the loaded parts falls back to automatic detection.

## Saving and presets

**Save** commits the current edit. **Cancel** restores the previous values. **Reset** restores the included value or the default for the current target. Navigation and editor history apply to the current session.

Personal settings under `settings/hotw/` take precedence over the package defaults.

| File | Scope |
| --- | --- |
| `body.json` | Body position and posture by vehicle |
| `hands.json` | Wheel poses and control grips by part and hand |
| `feet.json` | Pedal and resting poses |
| `character.json` | Driver selection and appearance |
| `interface.json` | Language, visibility, animation, and debug preferences |

The matching included pose files are `hotw/bodyDefaults.json`, `hotw/handsDefaults.json`, and `hotw/feetDefaults.json`. Use the body, wheel, and pedal export tools in `Source/tools/` to promote an author calibration to an included default. The loader also supports older wheel and pedal settings.

## Animation and contact detection

The shifter animation supports manual levers, automatic selectors, column shifters, and paddles. On supported manual cars, a driver-operated clutch can start the reach before the shift. The hand can wait on the lever until the clutch is released. The handbrake reach uses the handbrake input and can return to the wheel after release. Applying the parking brake at spawn does not count as a driver input.

Shifter and handbrake contacts are resolved from the moving part or included vehicle data. A prop grip can be offset from its pivot. The runtime converts the contact from the part's local coordinates to vehicle space on each update. Hand positions and rotations are saved with the part key, so repeat edits use the same coordinate system.

In first person, explicitly following the camera lets the head follow its vertical movement. The forward-looking preference still applies where camera following is inactive. In-game debugging can display targets, bones, and pose values while editing.
