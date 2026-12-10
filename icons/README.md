# Database-ID icon folders

The GUI's generated icon copies use database IDs rather than KCD2 asset names.
Each file is a WebP image for one item and one colour:

```text
icons/by_id/{BodyPartId}/{ItemId}/{ItemId}-{ColourId}.webp
```

For example, `icons/by_id/3/49/49-6.webp` is item 49's colour 6 icon in the
Torso body-part folder. Items covering multiple body parts have a copy under
each covered body-part ID. Colour IDs are the `Colour.colourId` values in
`db/KCD3item.db`.

| BodyPartId | Body part | Folder |
|---:|---|---|
| 1 | Head | `by_id/1/` |
| 2 | Neck | `by_id/2/` |
| 3 | Torso | `by_id/3/` |
| 4 | Shoulders | `by_id/4/` |
| 5 | Arms | `by_id/5/` |
| 6 | Elbows | `by_id/6/` |
| 7 | Forearms | `by_id/7/` |
| 8 | Hands | `by_id/8/` |
| 9 | Waist | `by_id/9/` |
| 10 | Thighs | `by_id/10/` |
| 11 | Knees | `by_id/11/` |
| 12 | Legs | `by_id/12/` |
| 13 | Feet | `by_id/13/` |

`icons/Body/`, `icons/Arms/`, and the other named folders contain the original
KCD2 source assets. They are retained for source attribution and regeneration;
the application resolves generated copies through `by_id/`. The source icon
closest in perceptual average colour to each database colour is selected from
the item's mapped KCD2 icon group.

Right-click an item in the GUI to edit its icon. By default the editor writes
database-ID copies in this tree. Enable **Save as override** to instead store
an override in `icons/custom/` and index it in `icons/icon_overrides.json`.
