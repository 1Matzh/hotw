# Create and test a local character

## Prepare the model

Use the [shared HOTW deformation rig](https://github.com/1Matzh/hotw-hub/blob/characters/rig/hotw-humanoid-v4.json) for a new character. Keep the hierarchy, standing bind pose, and all 74 runtime joint IDs, from `hotw_v4_0` through `hotw_v4_73`. The rig JSON maps those IDs to readable names. In the exported Collada, the skin's joint lists and visual-scene joints must refer to the same runtime IDs. Bind your mesh to the shared rig and keep the authored vertex weights and inverse bind matrices together when exporting.

Save the game-ready Collada as `fullbody.xml`. Use the built-in [HOTW Driver model](../mod/hotw/humanoid/driver.xml) as a reference for the skin controllers. The [`hotw_pose` clip](../tools/pose_clock.py) animates a separate clock node so BeamNG updates the pose that HOTW applies to the character. Keep the skin and this animation clip when preparing the final export. If a Blender export triggers a loading error, see [the Collada skin-weight checks](#fix-the-sizeriglua-line-68-assertion).

## Install and test locally

1. Find the active character destination in **Pause → Mods → HOTW Settings → Character → Download more characters**. The default is `<BeamNG user folder>/hotw/characters/`. The folder shown in the dialog takes precedence if you changed it. For a default installation without the Hub, use the default path in the active BeamNG user folder.
2. Create one unpacked subfolder per character. This example uses `<destination>/my-driver/`. Use an ID of up to 40 lowercase letters, digits, hyphens, or underscores, starting with a letter or digit. The ID `default` is reserved.
3. Put the following files directly inside that subfolder. Save any referenced textures beneath it as well.

   | File | Purpose |
   | --- | --- |
   | `character.json` | Folder ID, display name, and credits |
   | `fullbody.xml` | Game-ready rigged Collada model |
   | `fullbody.json` | Rig declarations and exported mesh names |
   | `feet.json` | Per-side sole contacts and directions |
   | `materials.json` | BeamNG materials used by the model |
   | `colors.json` | Optional recolor bindings. Use `[]` for a character without recoloring |
   | `thumbnail.png` | Character selector portrait |

4. Open **Character** in HOTW again and select the character. When the Hub is connected to the game, it also lists the character in **Installed** with the **Local** label. A local character uses the files in its own folder. The catalog manifest, file hashes, and `hotw-installed.json` belong to catalog downloads.
5. Restart BeamNG after replacing a model you already loaded. During iteration, you can also change an optional `revision` number in the local `character.json` and reopen **Character** to ask HOTW to reload it.

If the character is missing from the selector, check the active destination, the folder name, the ID in `character.json`, and the required filenames. If it appears and throws an error when selected, start with the export and the reported error.

## Character and mesh metadata

Example `character.json` for the `my-driver` folder.

```json
{
  "id": "my-driver",
  "name": "My Driver",
  "authors": ["Your name"]
}
```

Example `fullbody.json` entries for an exported upper-body mesh and a separate head.

```json
{
  "skeletonProfile": "hotw-humanoid-v4",
  "boneCount": 74,
  "meshes": [
    { "name": "rig_hotw_body_my_driver", "part": "body" },
    { "name": "rig_hotw_head_my_driver", "part": "head" }
  ]
}
```

List every exported mesh with its exact name. The `part` field describes the mesh, and the renderer uses name patterns for visibility. Use names containing `rig_hotw_head_` for head meshes that should be hidden in first person. Use `rig_hotw_lowerbody` for lower-body meshes, `rig_hotw_gloves_` for hands, and `rig_hotw_sleeves_` for arms. See the [built-in mesh list](../mod/hotw/humanoid/fullbody.json) for more examples.

In `materials.json`, use the same material name in the object key, `name`, `mapTo`, and the model's material binding. For `my-driver`, a material name could be `hotw_character_my_driver_body`. Replace hyphens with underscores in the material name and keep the original folder ID in texture paths, for example `/hotw/characters/my-driver/textures/body.color.png`. HOTW resolves the canonical paths through the active destination. See the [Hub material and submission guide](https://github.com/1Matzh/hotw-hub/blob/characters/README.md#roughness-and-motion-blur) for the catalog material conventions.

## Set the sole contacts in feet.json

For the shared v4 rig, `contacts.L` and `contacts.R` each use their own foot joint's bind-local coordinate system. The left frame is `foot.L` (`hotw_v4_58`) and the right frame is `foot.R` (`hotw_v4_63`). The rig identifies `hotw_v4_60` as the left toe endpoint and `hotw_v4_68` as the left shin endpoint. The heel point comes from the shoe mesh.

| Field | Value |
| --- | --- |
| `position` | Contact point on the forefoot of the sole, in metres |
| `heel` | Contact point on the rear of the sole, in metres |
| `forward` | Unit vector pointing toward the toes |
| `up` | Unit vector pointing up from the sole |

Choose the forefoot and heel points on the shoe in the exported bind pose. Put the points and the foot's bind matrix in the same model space. Apply the inverse foot bind matrix to both points. For `forward` and `up`, apply only the linear part of that inverse and normalize the resulting vectors. The built-in Driver export uses model-space `[0, -1, 0]` for forward and `[0, 0, 1]` for up before that conversion.

This rounded example comes from the [built-in Driver's feet.json](../mod/hotw/humanoid/feet.json). Measure your own shoes to get the contact points for your mesh.

```json
{
  "contacts": {
    "L": {
      "position": [0.000245, 0.233736, 0.046043],
      "heel": [0.000094, 0.034145, -0.110151],
      "forward": [0.156153, 0.778980, 0.607295],
      "up": [-0.072977, -0.604057, 0.793593]
    },
    "R": {
      "position": [-0.013705, 0.234383, 0.046017],
      "heel": [-0.014494, 0.034374, -0.108371],
      "forward": [-0.153440, 0.782554, 0.603379],
      "up": [0.074144, -0.599770, 0.796730]
    }
  }
}
```

## Fix the sizeRig.lua line 68 assertion

If character selection fails with `Could not change character: [string "lua/common/hotw/sizeRig.lua"]:68: assertion failed!`, check `fullbody.xml` first. In the HOTW 1.0.2 build, that assertion looks for a skin-weight `<float_array>` whose `id` ends in `_weights_array`. The check runs during model loading, even at the default size. See [sizeRig.lua](../mod/lua/common/hotw/sizeRig.lua#L64-L78).

1. In each `<skin>` controller, find the `<input semantic="WEIGHT">` inside `<vertex_weights>` and follow its `source="#…"` to the weight source.
2. Check the `id` of the `<float_array>` inside that source. If it uses a different naming convention, give the array a unique ID ending in `_weights_array` and update the accessor's `source="#…"` and any other references to that array ID. The weight input still points to the enclosing source.
3. Keep the exported weight values, counts, joint order, and vertex indices intact. Repeat the check for each skinned mesh. The resizer also recognizes `_binds_array` for inverse bind matrices and `_pos_array` for vertex positions when resizing the model. Follow the built-in model's layout for those arrays as well.

The weight source below illustrates the ID and reference pattern. Keep the values and counts generated for your own model.

```xml
<source id="my_mesh_weights">
  <float_array id="my_mesh_weights_array" count="1">1</float_array>
  <technique_common>
    <accessor source="#my_mesh_weights_array" count="1" stride="1">
      <param name="WEIGHT" type="float"/>
    </accessor>
  </technique_common>
</source>
<!-- Inside vertex_weights -->
<input semantic="WEIGHT" source="#my_mesh_weights" offset="1"/>
```

If the same assertion persists, share the HOTW version, the relevant log line, and the `WEIGHT` input and opening tags for its `source`, `float_array`, and `accessor`. The line number can vary by release.
