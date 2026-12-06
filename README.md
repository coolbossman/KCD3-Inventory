í# KCD Armour & Clothing – relational database

## Running the wardrobe GUI

Run `python KCD3Game.py` from this folder to open the dress-up inventory. The code
is split between `KCD3Game.py` (launcher), `inventory_gui.py` (Tkinter interface),
and `inventory_data.py` (SQLite and parquet loading).

Click a body slot to filter the item list to compatible items, then search within
those results. Click the selected slot again or use **Show all items** to return
to the full catalogue. The catalogue groups items by category and shows an icon,
material, quality, thickness, colour, weight, durability, price, and defence.
Click a column heading to sort items within their category; clicking it again
reverses the order. Expand an item row to browse its available colours. Choose
quality and thickness in the variant controls below the catalogue; those controls
also let you change colour and show the selected variant's stats.

Exact item-and-colour icons can be named `itemid-colourid.webp`, for example
`49-6.webp`; these take priority over the internal-name assets. The Kastenbrust
(item 49) test icon is `icons/49-6.webp`. Existing KCD2-style icons are also
copied into `icons/BodyPart/Item/` folders. The original files are kept in place;
the copies move the item prefix into the folder name, for example
`icons/Body/GambesonLong01/m01_C3_icon.webp`. The GUI matches these by item-name
tokens and body-part folder. Their internal palette codes are not mapped to the
database colour IDs, so these copies provide a generic item image; use numeric
`itemid-colourid.webp` names when an exact colour-specific image is available.
Pillow is required to read WebP files.
Right-click an item in the catalogue or an equipped slot to open the icon editor.
Choose an image to save a 64x64 WebP override for that item and colour; overrides
are stored under `icons/custom/` and indexed by `icons/icon_overrides.json`.

Equipped body slots show the icon and details for the outermost equipped item
(highest layer ID). Hover over a slot to see the icons and variants of every item
covering it, including the layer number and the number of items covering the slot.
Drag a catalogue item onto its compatible body slot to equip it; drag an equipped
item from a slot or the selected-slot item list back onto the catalogue to remove
it. In the selected-item comparison, each stat is coloured green when it is higher,
red when lower, and neutral when unchanged compared with the item currently
equipped in that same layer. If no item is equipped in that layer, the comparison
shows `0.0`.

The quality selector uses a bronze-to-gold colour scale. Expanded colour variants
are tinted using the colour names; catalogue rows are not coloured by quality, and
the Colour column shows the name without a swatch. These tints are approximations
because the database does not store RGB values.

## Building Windows and Linux distributions

Build on the platform you want to distribute for; PyInstaller does not
cross-compile between Windows and Linux. Use Python 3.12, install the build
dependencies, and run the cross-platform build script:

```sh
python -m pip install -r requirements-build.txt
python build.py
```

The script creates a one-folder application and an archive under `dist/`:

- Windows: `KCD3Wardrobe.exe` in `dist/KCD3Wardrobe/` and
  `dist/KCD3Wardrobe-windows.zip`.
- Linux: `KCD3Wardrobe` in `dist/KCD3Wardrobe/` and
  `dist/KCD3Wardrobe-linux.tar.gz`.

Distribute the whole archive, not just the executable. It includes PyInstaller's
`_internal/` runtime folder plus `db/`, `icons/`, and `outfits/`. The packaged
stats cache is a compressed JSON export of `db/itemUID.parquet`, so the
application bundle does not include pandas or PyArrow. Only the organized
subfolders of `icons/` and any `icons/custom/` overrides are included; icons
directly under `icons/` are omitted.
The app reads the database, stats cache, and icons from folders beside the
executable. Outfit JSON files in `outfits/` can be loaded through the app's
**Load from file...** dialog. Linux builds should be made on an Ubuntu version no
newer than the target system because Linux binaries depend on the system's glibc
version. The CI Linux archive is built on Ubuntu 22.04 for x86-64; use a
compatible glibc version or a newer Linux distribution.

The **Build desktop distributions** GitHub Actions workflow builds both
platforms. Run it manually from the Actions tab or push a version tag such as
`v1.0.0`, then download the Windows and Linux artifacts from the workflow run.

## Settings and developer mode

Open **Options → Settings...** to enable developer tools or choose the `dark` or
`steel` colour scheme. Settings are stored in `settings.json` beside the program.
Changing settings requires restarting the application. Developer tools are
hidden unless Dev Mode is enabled.

Dev Mode adds an item editor for creating, editing, and deleting rows in the
SQLite `Item` table. It also lets you create `ParentItem` groups. Saves are held
in a local database transaction while the editor is open; closing the editor
commits the changes and regenerates stats once. The mapping review lists names
from `icons/iconid.csv` that are already represented, safely inferred, or need
review. The supplied file
has an `.xlsx` workbook format despite its `.csv` filename. Predicted records are
marked in the `ItemEstimate` table and include notes about inferred category,
material, coverage, and area. Items whose category or coverage cannot be
determined confidently are left for review rather than inserted with guesses.

The five **Outfit** buttons switch between independent armour, weapon, and belt
loadouts in the editor. Use **Save to file...** and **Load from file...** to export or
restore an outfit as JSON. Files are checked against the current item and variant
database before they replace the active outfit.

The **Weapons & Belt** tab provides a small built-in sample catalogue with main-
hand, off-hand, ranged, quiver, belt, and two pouch slots. Its sample damage,
reach, and weight values are illustrative only; they are not read from the item
database.

The window opens at a size that fits the current screen and adjusts its font and
icon scale when resized. The GUI uses an installed Unifraktur/Blackletter family
when Tk can see one. The installed `fonts-conda-forge` package in this environment
provides Ubuntu, Inconsolata, DejaVu Sans Mono, and Source Code Pro, but no
blackletter family; therefore a standard available font is used as the fallback.

The body-part defence table sums the equipped items' stab, slash, and bludgeon
defence for every body part they cover. `N/A` means that stat is unavailable; an
asterisk means the displayed sum omits one or more unavailable values. The current
Parquet includes rows for all items covering elbows, knees, and feet. However,
Plate Couters (item 91), Plate (item 110), and Plate Soles (item 48) have no
available defence values in those rows, so those dashes are data gaps rather than
a missing GUI row. Layers can overlap; items in the same slot and layer replace
one another.

Dependent item choices appear as dropdowns when selecting a parent item. Cuirasses
offer Faulds, Culets, and Tassets; helmets and spaulders offer related items where
available. Dependent items can also be selected from their body slot once their
parent is equipped. Removing a parent removes its attached dependents.

The source GUI reads `db/KCD3item.db` and `db/itemUID.parquet`. To generate or
refresh the stats parquet from this project folder, run
`python -c "from readDB import recreate_stats_table; recreate_stats_table()"`.
The source GUI requires PyArrow and Pillow; the stats generator additionally
requires pandas. These build dependencies are not needed to run the packaged
application. Packaged Dev Mode uses the built-in stats calculator and does not
need pandas or PyArrow. Pillow remains necessary to load WebP icons, so converting
the current assets to DDS would not remove that runtime dependency. Outfit slots
are held in memory and reset when the app closes; save them to JSON to keep them
between runs.
