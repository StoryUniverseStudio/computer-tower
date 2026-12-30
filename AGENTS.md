# Computer tower: notes for AI agents

One adjustable desktop computer tower for Blender, like those of about 2005, with a finished front and back. `README.md` explains it to people. This file covers what you need to use or change it.

## Files

| File | What it is |
|---|---|
| `Computer tower.blend` | One adjustable object |
| `Computer tower - *.blend` | The ready-made ones, as plain meshes |
| `source/computer_tower.py` | The node group. **This is the master** |
| `source/build.py` | The ready-made list, and rebuilds every `.blend` here |
| `asset.json` | The version. [Format](https://github.com/StoryUniverseStudio/asset-format) |

## Use it from Python

```python
import bpy

with bpy.data.libraries.load("Computer tower.blend", link=False) as (src, dst):
    dst.objects = ["Computer tower"]
tower = dst.objects[0]
bpy.context.scene.collection.objects.link(tower)

modifier = tower.modifiers["Computer tower"]
ids = {s.name: s.identifier for s in modifier.node_group.interface.items_tree if s.item_type == "SOCKET" and s.in_out == "INPUT"}
getattr(modifier.properties.inputs, ids["Disc drives"]).value = 1
getattr(modifier.properties.inputs, ids["Floppy drive"]).value = False
tower.update_tag()
```

## What to rely on

- **Ready-made objects:** `Tower`, `Tower one drive`, `Tower tall`.
- **Origin:** under the middle. The front faces -Y.
- **Power socket:** on the back, at X -0.052, 46 mm below the top.
- **Monitor port:** at X -0.0645, 190 mm below the top. **USB ports:** at X -0.0715, from 121 to 150 mm below the top.
- **Material slots:** `Case`, `Front`, `Trim`, `Buttons`, `Metal`, `Light`. **UVs:** `UVMap`, in metres. **Attributes:** `wear`, on points, 0 to 1.
- Units are metres.

## Known traps

- **Objects in the shared files sit in a row,** so set the location after appending.
- **The drives don't open.**
- **There's nothing inside,** and the side panels don't come off.

## Change it

1. Edit `source/computer_tower.py`, or `READY_MADE` in `source/build.py`. New settings go last.
2. Run `blender -b --factory-startup --python-exit-code 1 -P source/build.py`. It stops if any surface has gaps.
3. Render the front and the back, with no drives and with all of them.
4. Keep object names, setting names and origins the same, because other models depend on them. If one has to change, make it a new major version.

## Rules for changes

- Keep everything CC0. Only add textures or models that are CC0 themselves, and link each one in the readme.
- Say in the readme that AI was used, and name the model.
- Don't put personal details, private project names or folder paths in any file. Blender writes your folder path into every `.blend` it saves, so search the uncompressed file for it before committing.
- Keep each file under 100 MB, which is GitHub's limit.
- Add a line to **Versions** in the readme, change `version` in `asset.json`, and tag the release to match.
- Keep the rest of `asset.json` true. After a rebuild, set each dependency to the version you built with. If you add or remove a texture, change `sources`.
