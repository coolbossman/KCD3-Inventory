# KCD Armour & Clothing – relational database

### Running the wardrobe GUI
Run `python KCD3Game.py` from this folder to open the dress-up inventory. Search by
item, parent item, category, material, style, tier, or item ID; select a result and
add it to the selected slot in the 4 × 6 loadout grid. Double-clicking a result also
adds it. Select a filled slot to remove or replace its item, or clear the whole
loadout. The loadout is held in memory and resets when the app closes.

The GUI reads `db/KCD3item.db`. It uses Python's built-in Tkinter and SQLite modules.

