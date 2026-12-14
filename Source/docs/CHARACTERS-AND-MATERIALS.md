# Characters and materials

The standalone package includes the HOTW Driver. HOTW Hub is an optional addon for browsing and installing additional characters. Compatible local characters use the same runtime format.

## Character assets

New submissions use the `hotw-humanoid-v4` deformation rig with 74 nodes, indexed from `hotw_v4_0` through `hotw_v4_73`. Preserve the bind pose, exported mesh metadata, foot contacts, and material names when preparing a character. A local character lives in an ID subfolder of the download destination shown in **Character → Download more characters**. Keep the canonical `/hotw/characters/<id>/` prefix in package materials and color maps. HOTW resolves those paths using the active installation folder. See the [Hub character guide](../tools/hub/README.md) for the required files and submission process.

The existing downloadable characters preserve their authored weights on the 57-node HOTW motion rig. These packages declare `hotw-motion-original-skin` and `originalSkin: true` in `fullbody.json` so that the game applies the motion pose directly to their skin.

The in-game importer uses the rig for the driver and passengers. Passengers use seat-specific placement and keep the resting leg pose. Character choice and appearance can change independently of the player's vehicle calibrations.

The source model for the HOTW Driver is `Source/assets/hotw_driver/substance-painter/HOTW_Driver_SharedRig.blend`. Exported runtime assets live in `Source/mod/hotw/humanoid/`. Blender authoring files for the animations live in `Source/animations/`. The authoring and conversion tools remain under `Source/tools/`.

## Appearance

Use **Clothing & accessories** and **Skin & hair** in the Character tab to apply an independent color to each group. **Original** restores the selected group. The active character's selections are kept in `settings/hotw/character.json`.

`hotw/characterColors.json` explicitly maps materials to color groups. Shared atlases can have separate material entries, as with Brian's clothing and hands. Keep unrelated parts such as eyes and teeth outside these groups. Color edits affect base color while preserving alpha and the source normal maps. Saving a recolor generates only the changed groups in the private appearance cache.

## Texture packaging

Use PBR materials with textures no larger than 2048 pixels per side. Keep original artwork in the editable assets. Runtime material maps reference cooked DDS copies, while the recoloring code also needs PNG sources for the affected base colors. `prepare_runtime_package.py` records those exact dependencies for the package. See [Motion blur by material](MOTION-BLUR-BY-MATERIAL.md) for the tag that lets character materials keep their authored roughness.
