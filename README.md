# KCD Armour & Clothing – relational database

## Running the wardrobe GUI

Run `python KCD3Game.py` from this folder to open the dress-up inventory. The code
is split between `KCD3Game.py` (launcher), `inventory_gui.py` (Tkinter interface),
and `inventory_data.py` (SQLite and parquet loading).

Click a body slot to filter the item list to compatible items, then search within
those results. Each item has Quality, Thickness, and Colour selectors. Clicking an
equipped item lets you change its variant. The body-part defence table sums the
equipped items' stab, slash, and bludgeon defence for every body part they cover.
Layers can overlap; items in the same slot and layer replace one another.

Dependent item choices appear as dropdowns when selecting a parent item. Cuirasses
offer Faulds, Culets, and Tassets; helmets and spaulders offer related items where
available. Dependent items can also be selected from their body slot once their
parent is equipped. Removing a parent removes its attached dependents.

The GUI reads `db/KCD3item.db` and `db/itemUID.parquet`. To generate or refresh the
stats parquet from this project folder, run
`python -c "from readDB import recreate_stats_table; recreate_stats_table()"`.
The GUI and generator require an environment with pandas and PyArrow installed.
The loadout is held in memory and resets when the app closes.