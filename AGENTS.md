# Computer tower: notes for AI agents

One adjustable desktop computer tower for Blender, like those of about 2005, with a finished front and back. `README.md` explains it to people.

**Read the [shared guide](https://github.com/StoryUniverseStudio/asset-format/blob/main/AGENT_GUIDE.md) first.** It covers getting, linking, changing and releasing any of our assets. This file covers only what is special about this one.

## Files

| File | What it is |
|---|---|
| `Computer tower.blend` | One adjustable object |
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

- **Origin:** under the middle. The front faces -Y.
- **Power socket:** on the back, at X -0.052, 46 mm below the top.
- **Monitor port:** at X -0.0645, 190 mm below the top. **USB ports:** at X -0.0715, from 121 to 150 mm below the top.
- **Material slots:** `Case`, `Front`, `Trim`, `Buttons`, `Metal`, `Light`. **UVs:** `UVMap`, in metres. **Attributes:** `wear`, on points, 0 to 1.
- Units are metres.

## Known traps

- **The drives don't open.**
- **There's nothing inside,** and the side panels don't come off.

## Change it

The script is `computer-tower/make.py` in [Asset authoring](https://github.com/StoryUniverseStudio/asset-authoring). Change it there, make the Blender file again with its `build.py`, then follow the shared guide. Common sizes are `presets` in `asset.json`. Render the front and the back, with no drives and with all of them, at all three detail levels.
