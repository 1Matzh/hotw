# Motion blur by material

HOTW 1.0.0 addresses a velocity mismatch in BeamNG.drive 0.40.6. The HOTW Driver is a separately rendered, skinned mesh attached to the vehicle seat. Its hands can remain on the steering wheel while the post-processing pass interprets the driver pixels as moving against the camera. HOTW identifies the driver's surfaces in the existing material buffer and handles them directly in the blur pass.

## Material tag

The suit, gloves, shoes, helmet shell, and opaque helmet hardware use PBR v1.5 materials. Their `roughnessFactor` is `253/255` (about `0.992157`). The stage uses this constant without a roughness texture, so the value is uniform across each marked surface. The base color and normal maps remain in use. Opaque surfaces that use clear coat keep its roughness at 1. The translucent visor uses its own roughness map and clear coat settings. [BeamNG Materials v1.5](https://documentation.beamng.com/modding/materials/materials_1.5/)

The opaque prepass already resolves which surface is visible at each pixel. Crossing fingers, sleeves in front of the torso, and parts of the cabin in front of the driver therefore use the same depth relationships as ordinary opaque meshes. Experiments with translucent clothing and Z-write disabled showed incorrect layering when those surfaces overlapped.

## Post-processing

[materialMotionBlur.lua](../mod/lua/common/hotw/materialMotionBlur.lua) registers a compute `PostEffect` before `OverlayRender`. It takes over from `PostFxMotionBlur` with HOTW enabled, motion blur enabled, a loaded player vehicle, Direct3D 12, and lighting quality above `Lowest`. It uses the game's `PostFXMotionBlurStrength` setting. Disabling HOTW, leaving the level, or unloading the extension returns control to the native effect according to the current graphics preference. [BeamNG Post Process Effects](https://documentation.beamng.com/modding/postfx/)

HOTW keeps `PostFxMotionBlur` enabled so BeamNG still prepares the vehicle velocity buffer using the game's player-vehicle motion blur setting. It moves the native color pass from `OverlayRender` to `HotwVelocityOnly`, a bin name that the renderer never dispatches. In BeamNG 0.40.6, the native motion blur effect still draws with the generic `skip` or `skipDraw` flag set, allowing it to blur the driver independently of the HOTW pass. Disabling the effect entirely also removes its vehicle velocity preparation and can smear rotating wheels. HOTW restores the original render bin when it releases the effect. [BeamNG vehicle motion and post-processing](https://documentation.beamng.com/modding/postfx/#postfx-and-upscaling)

The [compute shader](../mod/shaders/common/postFx/hotw/materialBlurMatteRenamed.cs.hlsl) reads scene color from `$backBuffer`, motion vectors from `#VelocityBuffer`, and material data from `#prepass[RT0]`. It writes each viewport's output back to the scene buffer.

1. Read the blue channel of the material buffer with a point lookup. A value within `0.002` of `253/255` marks the pixel. A marked destination receives the original scene color.
2. For other pixels, scale the velocity by the blur strength. Copy the original color for displacement below 0.7 pixels. Clamp the vector length to 24 pixels.
3. Average the center color with up to eight samples along the motion vector. Skip any sample whose material is marked and normalize by the accepted sample count.

The destination check keeps background colors from blurring into the driver. The sample check keeps the driver's color from streaking onto nearby surfaces. Other pixels use the game's motion vectors with the HOTW filter.

## Upscaling and split screen

With FSR 3, the scene color can be resolved at display resolution while the material and velocity buffers still use jittered render-resolution coordinates. The shader computes `bufferUV = colorUV + sceneJitterUV - sceneColorJitterUV` and converts each input with its own viewport parameters and texture dimensions. It applies the same alignment to the neighboring samples. Point sampling keeps the material tag from being interpolated with surrounding values. [BeamNG jitter and upscaling](https://documentation.beamng.com/modding/postfx/#jitter-and-jittered-uvs)

In split screen, each view uses its own viewport and buffers. The same material lookup protects a marked driver in either view. Seat, steering, pedal, and animation contacts continue to use the existing character renderer.

## Cost and limitations

The old approach added three passes around native motion blur to capture the scene, build an approximate mask, and restore pixels. The current implementation uses one compute pass and buffers the engine already produces. Marked pixels and pixels with short motion vectors skip the sampling loop. The cost depends on resolution, viewport configuration, and how much of the scene needs blur. Character animation has a separate cost.

The reserved roughness is a HOTW convention. An unrelated opaque material with the same effective value can be recognized accidentally. Roughness 1 was too common in the scenes tested. The default pilot uses the tag, and additional characters need compatible material definitions for the same protection. Translucent parts depend on the underlying opaque surface information. The pass runs after temporal color resolve where applicable, so artifacts already present in the upscaler output can remain.

After changing the tag or shader, validate compilation with a new shader path. During development, changing only the path recovered sharpness with the same shader bytes and material definitions, which is consistent with reuse of cached game shaders.

A native per-material exclusion flag in BeamNG's render buffers could support both checks in the game's own filter. That would let artists choose roughness independently and remove collisions with unrelated materials.
