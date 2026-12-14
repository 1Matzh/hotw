# Motion blur by material

HOTW 1.0.0 addresses a velocity mismatch in BeamNG.drive 0.40.6. The HOTW Driver is a separately rendered, skinned mesh attached to the vehicle seat. Its hands can remain on the steering wheel while the post-processing pass interprets the driver pixels as moving against the camera. HOTW identifies the driver's surfaces in the existing material buffer and handles them directly in the blur pass.

## Material tag

Materials with authored roughness set `subSurface: true` and `subSurfaceIntensity: 0.011764705882352941` (`3/255`) at the material level. BeamNG writes this coefficient into the alpha channel of its material prepass. HOTW reads that value independently of the roughness channel, so the material can keep its roughness value, roughness map, and metallic settings. The T-800 uses this marker with roughness `0.2` and metallic factor `1`. The opaque HOTW Driver visor also uses the marker, with a black base color, clear coat, and BeamNG's environment cubemap. [BeamNG prepass channels](https://documentation.beamng.com/modding/postfx/#reading-the-prepass)

Older character packages can still use the matte tag. That tag comes from a constant `roughnessFactor` of `253/255` (about `0.992157`) in PBR v1.5. Classic v1 stages can use `specularPower = 2 ** (3 + 13 * (2 / 255) ** 2)`, which BeamNG converts to the same roughness on load. The HOTW Driver's suit, gloves, shoes, and helmet shell still use the matte tag. Additional drivers retain the approved skin and eye settings, including the T-800's emissive eye map. [BeamNG Materials v1.5](https://documentation.beamng.com/modding/materials/materials_1.5/)

The opaque prepass already resolves which surface is visible at each pixel. Crossing fingers, sleeves in front of the torso, and parts of the cabin in front of the driver therefore use the same depth relationships as ordinary opaque meshes. Experiments with translucent clothing and Z-write disabled showed incorrect layering when those surfaces overlapped.

## Post-processing

[materialMotionBlur.lua](../mod/lua/common/hotw/materialMotionBlur.lua) registers a compute `PostEffect` before `OverlayRender`. It takes over from `PostFxMotionBlur` on Direct3D 12 and Vulkan when HOTW and motion blur are enabled, a player vehicle is loaded, and lighting quality is above `Lowest`. Both renderers use the same HLSL shader and the game's `PostFXMotionBlurStrength` setting. Disabling HOTW, leaving the level, or unloading the extension returns control to the native effect according to the current graphics preference. Mission exit and extension unload also delete the HOTW effect and shader objects. [BeamNG Post Process Effects](https://documentation.beamng.com/modding/postfx/)

HOTW keeps `PostFxMotionBlur` enabled so BeamNG still prepares the vehicle velocity buffer using the game's player-vehicle motion blur setting. It moves the native color pass from `OverlayRender` to `HotwVelocityOnly`, a bin name that the renderer never dispatches. In BeamNG 0.40.6, the native motion blur effect still draws with the generic `skip` or `skipDraw` flag set, allowing it to blur the driver independently of the HOTW pass. Disabling the effect entirely also removes its vehicle velocity preparation and can smear rotating wheels. HOTW restores the original render bin when it releases the effect. [BeamNG vehicle motion and post-processing](https://documentation.beamng.com/modding/postfx/#postfx-and-upscaling)

The [compute shader](../mod/shaders/common/postFx/hotw/depthWeightedMaterialMotionBlur.cs.hlsl) reads scene color from `$backBuffer`, motion vectors from `#VelocityBuffer`, and material data and depth from `#prepass[RT0]` and `#prepass[Depth]`. It writes each viewport's output back to the scene buffer. [BeamNG prepass channels](https://documentation.beamng.com/modding/postfx/#reading-the-prepass)

1. Scale the velocity by the blur strength and the current viewport's pixel dimensions. Copy the original color for displacement below 0.7 pixels, before reading the material and depth buffers.
2. Read the blue and alpha channels of the material buffer with a point lookup. The shader accepts a subsurface marker of `3/255` or the older roughness marker of `253/255`, each within `0.002`. Marked destinations keep the original color. Clamp the remaining motion vectors to 24 pixels. For motion under two pixels, skip the filter if both ends of the point-sampled span read the center pixel.
3. Test up to eight samples along the motion vector. Skip marked materials. Weight each remaining sample by its depth and velocity relative to the destination. An extra depth read along the sampling axis estimates the surface slope at grazing angles. Sharp foreground surfaces contribute less to samples in a moving background. Read scene color only for taps with positive weights, then normalize by their combined weight.

The destination check keeps background colors from blurring into the driver. The sample check keeps the driver's color from streaking onto nearby surfaces. Other pixels use the game's motion vectors with the HOTW filter.

## Upscaling and split screen

With FSR 3, the scene color can be resolved at display resolution while the material and velocity buffers still use jittered render-resolution coordinates. The shader computes `bufferUV = colorUV + sceneJitterUV - sceneColorJitterUV` and converts each input with its own viewport parameters and texture dimensions. It applies the same alignment to the neighboring samples. Point sampling keeps the material tag from being interpolated with surrounding values. [BeamNG jitter and upscaling](https://documentation.beamng.com/modding/postfx/#jitter-and-jittered-uvs)

In split screen, each view uses its own viewport and buffers. The same material lookup protects a marked driver in either view. Seat, steering, pedal, and animation contacts continue to use the existing character renderer.

## Cost and limitations

The old approach added three passes around native motion blur to capture the scene, build an approximate mask, and restore pixels. The current implementation uses one compute pass and buffers the engine already produces. Marked pixels and pixels with short motion vectors skip the sampling loop. Depth and velocity weighting add buffer reads compared with the earlier equal-weight filter. This pass samples along the destination's own motion vector. Native motion blur also performs neighborhood velocity reduction and dilation. The cost depends on resolution, viewport configuration, and how much of the scene needs blur. Character animation has a separate cost.

The reserved values are HOTW conventions and can also match unrelated materials that use the same effective values. The subsurface marker uses a small real lighting coefficient. Translucent materials need to be checked in-game because their prepass coverage depends on BeamNG's material path. The pass runs after temporal color resolve where applicable, so artifacts already present in the upscaler output can remain.

After changing the tag or shader, validate compilation with a new shader path. During development, changing only the path recovered sharpness with the same shader bytes and material definitions, which is consistent with reuse of cached game shaders.

A native per-material exclusion flag in BeamNG's render buffers could support both checks in the game's own filter. That would let artists choose roughness independently and remove collisions with unrelated materials.
