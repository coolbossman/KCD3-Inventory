import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from app_paths import APP_DIRECTORY, IS_FROZEN
from database_admin import analyze_icon_items, write_icon_item_report
from inventory_data import DATABASE_PATH, recreate_stats_table


MAPPING_PATH = APP_DIRECTORY / "icons" / (
    "icon_name_map.json" if IS_FROZEN else "iconid.csv"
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
        self.window.title("Developer — Item database")
        self.window.geometry("1120x760")
        self.window.minsize(820, 560)
        self.window.transient(parent)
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
        ttk.Button(
            list_panel,
            text="Regenerate stats",
            command=self._regenerate_stats,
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
        ttk.Button(buttons, text="Close", command=self.window.destroy).pack(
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
        with sqlite3.connect(DATABASE_PATH) as connection:
            for field, query in queries.items():
                values = [
                    f"{row[0]} — {row[1]}"
                    for row in connection.execute(query)
                ]
                if self.references[field]._reference_optional:
                    values.insert(0, "None")
                self.references[field].configure(values=values)

    def _refresh_item_list(self):
        query = self.search_var.get().strip()
        pattern = f"%{query}%"
        for iid in self.item_tree.get_children():
            self.item_tree.delete(iid)
        with sqlite3.connect(DATABASE_PATH) as connection:
            connection.execute(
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
            rows = connection.execute(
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
        with sqlite3.connect(DATABASE_PATH) as connection:
            connection.row_factory = sqlite3.Row
            row = connection.execute(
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

    def _new_item(self):
        with sqlite3.connect(DATABASE_PATH) as connection:
            next_id = connection.execute(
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
        self.variables["tierId"].set(self._reference_label("tierId", 2))
        self.variables["coverageId"].set(self._reference_label("coverageId", 0))

    def _reference_label(self, field, value):
        if value is None:
            return "None"
        prefix = f"{value} — "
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
            return int(value.split(" — ", 1)[0])
        except (ValueError, IndexError) as error:
            raise ValueError(f"Choose a valid {field}.") from error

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
            with sqlite3.connect(DATABASE_PATH) as connection:
                if self.item_variables is None:
                    connection.execute(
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
                    connection.execute(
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

        try:
            variant_count = recreate_stats_table()
        except (ImportError, OSError, sqlite3.Error, ValueError) as error:
            messagebox.showerror(
                "Item saved; stats regeneration failed",
                f"The Item table change was saved, but stats could not be rebuilt:\n\n{error}",
                parent=self.window,
            )
            self._refresh_item_list()
            return

        self.on_change()
        self._refresh_reference_values_after_add()
        self._refresh_item_list()
        if self.item_tree.exists(str(item_id)):
            self.item_tree.selection_set(str(item_id))
            self.item_tree.see(str(item_id))
        messagebox.showinfo(
            "Item saved",
            f"Saved item {item_id}. Regenerated {variant_count:,} variant rows.",
            parent=self.window,
        )

    def _refresh_reference_values_after_add(self):
        self._load_reference_values()

    def _regenerate_stats(self):
        try:
            count = recreate_stats_table()
        except (ImportError, OSError, sqlite3.Error, ValueError) as error:
            messagebox.showerror(
                "Could not regenerate stats",
                str(error),
                parent=self.window,
            )
            return
        self.on_change()
        messagebox.showinfo(
            "Stats regenerated",
            f"Rebuilt {count:,} item variant rows.",
            parent=self.window,
        )


class IconMappingReviewWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Developer — Icon mapping review")
        self.window.geometry("900x620")
        self.window.minsize(680, 440)
        self.window.transient(parent)
        self.results = analyze_icon_items(DATABASE_PATH, MAPPING_PATH)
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
            text="Export review CSV…",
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
            write_icon_item_report(self.results, filename)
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
