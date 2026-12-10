import sqlite3
import tkinter as tk
from tkinter import messagebox

from Code.app_paths import IS_FROZEN
from Code.app_settings import load_settings
from Code.inventory_data import load_body_parts, load_item_stats
from Code.inventory_gui import InventoryApp, configure_theme


def main():
    root = tk.Tk()
    try:
        settings = load_settings()
        configure_theme(settings["theme"])
        body_parts = load_body_parts()
        variants_by_item, lookup_names = load_item_stats()
        InventoryApp(
            root,
            body_parts,
            variants_by_item,
            lookup_names,
            settings,
        )
    except (ImportError, OSError, sqlite3.Error, ValueError) as error:
        instructions = (
            "Ensure the distribution contains db/KCD3item.db and "
            "db/itemUID.json.gz."
            if IS_FROZEN
            else "Regenerate the item stats with `recreate_stats_table()` in "
            "Code/readDB.py and install PyArrow and Pillow."
        )
        messagebox.showerror(
            "Could not load wardrobe data",
            f"{error}\n\n{instructions}",
            parent=root,
        )
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    main()
