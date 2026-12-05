import sqlite3
import tkinter as tk
from tkinter import messagebox

from inventory_data import load_body_parts, load_item_stats
from inventory_gui import InventoryApp


def main():
    root = tk.Tk()
    try:
        body_parts = load_body_parts()
        variants_by_item, lookup_names = load_item_stats()
        InventoryApp(root, body_parts, variants_by_item, lookup_names)
    except (ImportError, OSError, sqlite3.Error, ValueError) as error:
        messagebox.showerror(
            "Could not load wardrobe data",
            f"{error}\n\nRegenerate the item stats with "
            "`recreate_stats_table()` in readDB.py and install pandas, "
            "PyArrow, and Pillow.",
            parent=root,
        )
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    main()
