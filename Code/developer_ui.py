import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from Code.app_paths import APP_DIRECTORY, IS_FROZEN
from Code.icon_assets import (
    analyze_database_icon_import,
    write_database_icon_report,
)
from Code.inventory_data import DATABASE_PATH, recreate_stats_table


SOURCE_MAPPING_PATH = APP_DIRECTORY / "icons" / "iconid2.csv"
LEGACY_MAPPING_PATH = APP_DIRECTORY / "icons" / "iconid.csv"
MAPPING_PATH = (
    APP_DIRECTORY / "icons" / "icon_name_map.json"
    if IS_FROZEN
    else (
        SOURCE_MAPPING_PATH
        if SOURCE_MAPPING_PATH.is_file()
        else LEGACY_MAPPING_PATH
    )
)
REPORT_PATH = APP_DIRECTORY / "icons" / "iconid_import_report.csv"


class ItemEditorWindow:
    ITEM_FIELDS = (
        "itemId",
        "name",
        "categoryId",
        "materialId",
        "styleId",
        "parentItemId",
        "canCoatOfArms",
        "areaM2",
        "tierId",
        "coverageId",
        "canAventail",
    )

    def __init__(self, parent, on_change):
        self.parent = parent
        self.on_change = on_change
        self.window = tk.Toplevel(parent)
        self.window.title("Developer - Item database")
        self.window.geometry("1120x760")
        self.window.minsize(820, 560)
        self.window.transient(parent)
        self.connection = sqlite3.connect(DATABASE_PATH)
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS ItemEstimate (
                itemId INTEGER PRIMARY KEY,
                mappingName TEXT NOT NULL,
                iconIds TEXT NOT NULL,
                estimateNote TEXT NOT NULL,
                FOREIGN KEY(itemId) REFERENCES Item(itemId)
            )
            """
        )
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.dirty = False
        self.window.protocol("WM_DELETE_WINDOW", self._close)
        self.variables = {
            field: tk.StringVar()
            for field in self.ITEM_FIELDS
        }
        self.references = {}
        self._build()
        self._load_reference_values()
        self._refresh_item_list()
        self._new_item()

    def _build(self):
        self.window.columnconfigure(0, weight=2)
        self.window.columnconfigure(1, weight=3)
        self.window.rowconfigure(0, weight=1)

        list_panel = ttk.Frame(self.window, padding=12)
        list_panel.grid(row=0, column=0, sticky="nsew")
        list_panel.columnconfigure(0, weight=1)
        list_panel.rowconfigure(1, weight=1)
        ttk.Label(list_panel, text="ITEMS").grid(row=0, column=0, sticky="w")
        self.search_var = tk.StringVar()
        ttk.Entry(list_panel, textvariable=self.search_var).grid(
            row=0,
            column=1,
            sticky="ew",
            padx=(8, 0),
        )
        self.search_var.trace_add("write", lambda *_: self._refresh_item_list())
        self.item_tree = ttk.Treeview(
            list_panel,
            columns=("category", "material"),
            show="tree headings",
            selectmode="browse",
        )
        self.item_tree.heading("#0", text="Name")
        self.item_tree.heading("category", text="Category")
        self.item_tree.heading("material", text="Material")
        self.item_tree.column("#0", width=220)
        self.item_tree.column("category", width=100)
        self.item_tree.column("material", width=90)
        self.item_tree.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=8)
        self.item_tree.bind("<<TreeviewSelect>>", self._on_item_selected)
        ttk.Button(
            list_panel,
            text="New item",
            command=self._new_item,
        ).grid(row=2, column=0, sticky="w")
        ttk.Label(
            list_panel,
            text="Saved changes are committed and stats rebuilt when you close.",
            wraplength=320,
        ).grid(row=2, column=1, sticky="e")
        self.status_label = ttk.Label(list_panel, text="")
        self.status_label.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))

        form = ttk.LabelFrame(self.window, text="Item fields", padding=14)
        form.grid(row=0, column=1, sticky="nsew", padx=(0, 12), pady=12)
        form.columnconfigure(1, weight=1)
        self.item_id_entry = ttk.Entry(form, textvariable=self.variables["itemId"])
        self._add_entry(form, "Item ID", "itemId", 0, self.item_id_entry)
        self._add_entry(form, "Name", "name", 1)
        self._add_reference(form, "Category", "categoryId", "Category", 2)
        self._add_reference(form, "Material", "materialId", "Material", 3)
        self._add_reference(form, "Design tier", "tierId", "DesignTier", 4)
        self._add_reference(form, "Coverage", "coverageId", "ItemCoverage", 5)
        self._add_reference(form, "Style", "styleId", "Style", 6, optional=True)
        self._add_reference(
            form,
            "Parent group",
            "parentItemId",
            "ParentItem",
            7,
            optional=True,
        )
        ttk.Button(
            form,
            text="New group",
            command=self._create_parent_group,
        ).grid(row=7, column=2, padx=(8, 0), pady=4)
        form.columnconfigure(2, weight=0)
        self._add_entry(form, "Area (m²)", "areaM2", 8)
        self.coa_var = tk.BooleanVar()
        self.aventail_var = tk.BooleanVar()
        ttk.Checkbutton(
            form,
            text="Can display coat of arms",
            variable=self.coa_var,
        ).grid(row=9, column=1, sticky="w", pady=4)
        ttk.Checkbutton(
            form,
            text="Can take an aventail",
            variable=self.aventail_var,
        ).grid(row=10, column=1, sticky="w", pady=4)
        ttk.Label(
            form,
            text=(
                "Editing base fields changes generated variant stats. "
                "Values marked as estimates are predictions, not game data."
            ),
            wraplength=420,
            justify="left",
        ).grid(row=11, column=0, columnspan=2, sticky="w", pady=(14, 8))
        buttons = ttk.Frame(form)
        buttons.grid(row=12, column=0, columnspan=2, sticky="e", pady=(8, 0))
        self.delete_button = ttk.Button(
            buttons,
            text="Delete item",
            command=self._delete_item,
            state="disabled",
        )
        self.delete_button.pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Close", command=self._close).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(buttons, text="Save item", command=self._save_item).pack(
            side="left"
        )

    def _add_entry(self, parent, title, field, row, widget=None):
        ttk.Label(parent, text=title).grid(row=row, column=0, sticky="w", pady=4)
        (widget or ttk.Entry(parent, textvariable=self.variables[field])).grid(
            row=row,
            column=1,
            sticky="ew",
            pady=4,
        )

    def _add_reference(self, parent, title, field, table, row, optional=False):
        ttk.Label(parent, text=title).grid(row=row, column=0, sticky="w", pady=4)
        values = ttk.Combobox(
            parent,
            textvariable=self.variables[field],
            state="readonly",
        )
        values.grid(row=row, column=1, sticky="ew", pady=4)
        values._reference_table = table
        values._reference_optional = optional
        self.references[field] = values

    def _load_reference_values(self):
        queries = {
            "categoryId": "SELECT categoryId, name FROM Category ORDER BY name",
            "materialId": "SELECT materialId, name FROM Material ORDER BY name",
            "tierId": "SELECT tierId, name FROM DesignTier ORDER BY tierId",
            "styleId": "SELECT styleId, name FROM Style ORDER BY name",
            "parentItemId": "SELECT parentItemId, name FROM ParentItem ORDER BY name",
            "coverageId": (
                "SELECT coverageId, MIN(coverageName) AS name "
                "FROM ItemCoverage GROUP BY coverageId ORDER BY coverageId"
            ),
        }
        for field, query in queries.items():
            values = [
                f"{row[0]} - {row[1]}"
                for row in self.connection.execute(query)
            ]
            if self.references[field]._reference_optional:
                values.insert(0, "None")
            self.references[field].configure(values=values)

    def _refresh_item_list(self):
        query = self.search_var.get().strip()
        pattern = f"%{query}%"
        for iid in self.item_tree.get_children():
            self.item_tree.delete(iid)
        rows = self.connection.execute(
            """
            SELECT i.itemId, i.name, c.name, m.name, e.itemId
            FROM Item AS i
            JOIN Category AS c ON c.categoryId = i.categoryId
            JOIN Material AS m ON m.materialId = i.materialId
            LEFT JOIN ItemEstimate AS e ON e.itemId = i.itemId
            WHERE ? = '%%'
               OR lower(i.name) LIKE lower(?)
               OR CAST(i.itemId AS TEXT) LIKE ?
            ORDER BY c.name COLLATE NOCASE, i.name COLLATE NOCASE
            """,
            (pattern, pattern, pattern),
        ).fetchall()
        for item_id, name, category, material, estimated_id in rows:
            label = f"{name}{' [estimate]' if estimated_id else ''}"
            self.item_tree.insert(
                "",
                "end",
                iid=str(item_id),
                text=label,
                values=(category, material),
            )
        self.status_label.configure(text=f"{len(rows)} items")

    def _on_item_selected(self, *_):
        selection = self.item_tree.selection()
        if not selection:
            return
        item_id = int(selection[0])
        self.connection.row_factory = sqlite3.Row
        row = self.connection.execute(
            "SELECT * FROM Item WHERE itemId = ?",
            (item_id,),
        ).fetchone()
        if row is None:
            return
        self.item_variables = dict(row)
        for field in self.ITEM_FIELDS:
            value = row[field]
            if field in self.references:
                self.variables[field].set(
                    self._reference_label(field, value)
                )
            elif field not in ("canCoatOfArms", "canAventail"):
                self.variables[field].set("" if value is None else str(value))
        self.coa_var.set(bool(row["canCoatOfArms"]))
        self.aventail_var.set(bool(row["canAventail"]))
        self.item_id_entry.configure(state="readonly")
        self.delete_button.configure(state="normal")

    def _new_item(self):
        next_id = self.connection.execute(
            "SELECT COALESCE(MAX(itemId), 0) + 1 FROM Item"
        ).fetchone()[0]
        self.item_tree.selection_remove(self.item_tree.selection())
        self.item_variables = None
        for variable in self.variables.values():
            variable.set("")
        self.variables["itemId"].set(str(next_id))
        self.coa_var.set(False)
        self.aventail_var.set(False)
        self.item_id_entry.configure(state="normal")
        self.delete_button.configure(state="disabled")
        self.variables["tierId"].set(self._reference_label("tierId", 2))
        self.variables["coverageId"].set(self._reference_label("coverageId", 0))

    def _reference_label(self, field, value):
        if value is None:
            return "None"
        prefix = f"{value} - "
        return next(
            (
                option
                for option in self.references[field]["values"]
                if option.startswith(prefix)
            ),
            "None",
        )

    def _reference_id(self, field, optional=False):
        value = self.variables[field].get()
        if optional and value == "None":
            return None
        try:
            return int(value.split(" - ", 1)[0])
        except (ValueError, IndexError) as error:
            raise ValueError(f"Choose a valid {field}.") from error

    def _create_parent_group(self):
        dialog = tk.Toplevel(self.window)
        dialog.title("Create parent group")
        dialog.transient(self.window)
        dialog.resizable(False, False)
        frame = ttk.Frame(dialog, padding=14)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        name_var = tk.StringVar()
        category_var = tk.StringVar()
        categories = self.connection.execute(
            "SELECT categoryId, name FROM Category ORDER BY name"
        ).fetchall()
        category_options = [f"{row[0]} - {row[1]}" for row in categories]
        ttk.Label(frame, text="Group name").grid(row=0, column=0, sticky="w")
        ttk.Entry(frame, textvariable=name_var, width=36).grid(
            row=0, column=1, sticky="ew", padx=(10, 0), pady=(0, 8)
        )
        ttk.Label(frame, text="Category").grid(row=1, column=0, sticky="w")
        category_combo = ttk.Combobox(
            frame,
            textvariable=category_var,
            values=category_options,
            state="readonly",
            width=34,
        )
        category_combo.grid(row=1, column=1, sticky="ew", padx=(10, 0))
        if category_options:
            category_combo.current(0)

        def save_group():
            name = name_var.get().strip()
            if not name:
                messagebox.showerror(
                    "Invalid parent group",
                    "Enter a group name.",
                    parent=dialog,
                )
                return
            try:
                category_id = int(category_var.get().split(" - ", 1)[0])
                duplicate = self.connection.execute(
                    """
                    SELECT 1 FROM ParentItem
                    WHERE categoryId = ? AND lower(name) = lower(?)
                    """,
                    (category_id, name),
                ).fetchone()
                if duplicate:
                    raise ValueError(
                        "A parent group with this name already exists "
                        "for the selected category."
                    )
                parent_item_id = self.connection.execute(
                    "SELECT COALESCE(MAX(parentItemId), 0) + 1 FROM ParentItem"
                ).fetchone()[0]
                self.connection.execute(
                    """
                    INSERT INTO ParentItem (parentItemId, name, categoryId)
                    VALUES (?, ?, ?)
                    """,
                    (parent_item_id, name, category_id),
                )
            except (sqlite3.Error, ValueError) as error:
                messagebox.showerror(
                    "Could not create parent group",
                    str(error),
                    parent=dialog,
                )
                return

            self.dirty = True
            self._load_reference_values()
            self.variables["parentItemId"].set(
                self._reference_label("parentItemId", parent_item_id)
            )
            self.status_label.configure(
                text=f"Created parent group '{name}'. Changes are pending until close."
            )
            dialog.destroy()

        buttons = ttk.Frame(frame)
        buttons.grid(row=2, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(buttons, text="Cancel", command=dialog.destroy).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(buttons, text="Create", command=save_group).pack(side="left")
        dialog.bind("<Return>", lambda *_: save_group())
        dialog.bind("<Escape>", lambda *_: dialog.destroy())
        dialog.grab_set()

    def _save_item(self):
        try:
            item_id = int(self.variables["itemId"].get())
            name = self.variables["name"].get().strip()
            if not name:
                raise ValueError("Item name is required.")
            area_m2 = float(self.variables["areaM2"].get())
            if area_m2 <= 0:
                raise ValueError("Area must be greater than zero.")
            values = (
                name,
                self._reference_id("categoryId"),
                self._reference_id("materialId"),
                self._reference_id("tierId"),
                self._reference_id("coverageId"),
                self._reference_id("styleId", optional=True),
                self._reference_id("parentItemId", optional=True),
                int(self.coa_var.get()),
                area_m2,
                int(self.aventail_var.get()),
            )
            if self.item_variables is None:
                self.connection.execute(
                    """
                    INSERT INTO Item (
                        itemId, name, categoryId, materialId, tierId,
                        coverageId, styleId, parentItemId, canCoatOfArms,
                        areaM2, canAventail
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (item_id, *values),
                )
            else:
                self.connection.execute(
                    """
                    UPDATE Item SET
                        name = ?, categoryId = ?, materialId = ?,
                        tierId = ?, coverageId = ?, styleId = ?,
                        parentItemId = ?, canCoatOfArms = ?, areaM2 = ?,
                        canAventail = ?
                    WHERE itemId = ?
                    """,
                    (*values, item_id),
                )
        except (OSError, sqlite3.Error, ValueError) as error:
            messagebox.showerror("Could not save item", str(error), parent=self.window)
            return

        self.dirty = True
        self._refresh_reference_values_after_add()
        self._refresh_item_list()
        if self.item_tree.exists(str(item_id)):
            self.item_tree.selection_set(str(item_id))
            self.item_tree.see(str(item_id))
        self.status_label.configure(
            text=f"Saved item {item_id}. Changes are pending until you close the editor."
        )

    def _refresh_reference_values_after_add(self):
        self._load_reference_values()

    def _delete_item(self):
        if self.item_variables is None:
            return
        item_id = int(self.item_variables["itemId"])
        name = self.item_variables["name"]
        if not messagebox.askyesno(
            "Delete item",
            f"Delete '{name}' (item {item_id})? This cannot be undone after closing the editor.",
            parent=self.window,
        ):
            return
        try:
            self.connection.execute(
                "DELETE FROM ItemEstimate WHERE itemId = ?",
                (item_id,),
            )
            cursor = self.connection.execute(
                "DELETE FROM Item WHERE itemId = ?",
                (item_id,),
            )
            if cursor.rowcount != 1:
                raise ValueError(f"Item {item_id} no longer exists.")
        except (sqlite3.Error, ValueError) as error:
            messagebox.showerror(
                "Could not delete item",
                str(error),
                parent=self.window,
            )
            return

        self.dirty = True
        self._refresh_item_list()
        self._new_item()
        self.status_label.configure(
            text=f"Deleted item {item_id}. Changes are pending until you close the editor."
        )

    def _close(self):
        if not self.dirty:
            self.connection.close()
            self.window.destroy()
            return
        try:
            self.connection.commit()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Could not commit item changes",
                str(error),
                parent=self.window,
            )
            return

        try:
            variant_count = recreate_stats_table()
        except (ImportError, OSError, sqlite3.Error, ValueError) as error:
            self.status_label.configure(
                text="Changes committed; stats rebuild failed. Close again to retry."
            )
            messagebox.showerror(
                "Changes committed; stats regeneration failed",
                f"The database changes were committed, but stats could not be rebuilt:\n\n{error}\n\nClose the editor again to retry.",
                parent=self.window,
            )
            return

        self.on_change()
        self.connection.close()
        self.window.destroy()
        messagebox.showinfo(
            "Changes committed",
            f"Committed item changes and regenerated {variant_count:,} variant rows.",
            parent=self.parent,
        )


class IconMappingReviewWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Developer - Icon mapping review")
        self.window.geometry("900x620")
        self.window.minsize(680, 440)
        self.window.transient(parent)
        self.results = analyze_database_icon_import(DATABASE_PATH, MAPPING_PATH)
        self._build()

    def _build(self):
        self.window.columnconfigure(0, weight=1)
        self.window.rowconfigure(1, weight=1)
        counts = {}
        for result in self.results:
            counts[result["status"]] = counts.get(result["status"], 0) + 1
        ttk.Label(
            self.window,
            text=(
                f"{counts.get('exists', 0)} present · "
                f"{counts.get('predicted', 0)} estimated · "
                f"{counts.get('review', 0)} need review"
            ),
            padding=10,
        ).grid(row=0, column=0, sticky="w")
        self.tree = ttk.Treeview(
            self.window,
            columns=("status", "icons"),
            show="tree headings",
        )
        self.tree.heading("#0", text="Mapped item name")
        self.tree.heading("status", text="Status")
        self.tree.heading("icons", text="Icon IDs")
        self.tree.column("#0", width=320)
        self.tree.column("status", width=110)
        self.tree.column("icons", width=300)
        self.tree.grid(row=1, column=0, sticky="nsew", padx=10)
        scrollbar = ttk.Scrollbar(
            self.window,
            orient="vertical",
            command=self.tree.yview,
        )
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.detail_var = tk.StringVar(value="Select an entry to see its note.")
        ttk.Label(
            self.window,
            textvariable=self.detail_var,
            wraplength=850,
            padding=10,
            justify="left",
        ).grid(row=2, column=0, sticky="ew")
        self.tree.bind("<<TreeviewSelect>>", self._show_details)
        for index, result in enumerate(self.results):
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                text=result["name"],
                values=(result["status"], ", ".join(result["icon_ids"])),
            )
        ttk.Button(
            self.window,
            text="Export review CSV...",
            command=self._export_report,
        ).grid(row=3, column=0, sticky="e", padx=10, pady=(0, 10))

    def _show_details(self, *_):
        selection = self.tree.selection()
        if not selection:
            return
        result = self.results[int(selection[0])]
        self.detail_var.set(result["reason"])

    def _export_report(self):
        filename = filedialog.asksaveasfilename(
            parent=self.window,
            title="Export icon mapping review",
            initialfile="iconid_import_report.csv",
            defaultextension=".csv",
            filetypes=(("CSV files", "*.csv"), ("All files", "*.*")),
        )
        if not filename:
            return
        try:
            write_database_icon_report(self.results, filename)
        except OSError as error:
            messagebox.showerror(
                "Could not export report",
                str(error),
                parent=self.window,
            )
            return
        messagebox.showinfo(
            "Report exported",
            f"Saved the mapping report to:\n{filename}",
            parent=self.window,
        )
