import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk


DATABASE_PATH = Path(__file__).resolve().parent / "db" / "KCD3item.db"
GRID_ROWS = 4
GRID_COLUMNS = 6
BACKGROUND = "#17191b"
PANEL = "#222629"
SLOT_BACKGROUND = "#2b3033"
ACCENT = "#c5a15b"
TEXT = "#e7e0d1"
MUTED_TEXT = "#a9a397"


def search_items(database_path, query=""):
    """Return matching wearable items and their display information."""
    if not Path(database_path).is_file():
        raise FileNotFoundError(f"Database not found: {database_path}")

    pattern = f"%{query.strip()}%"
    with sqlite3.connect(database_path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT
                i.itemId AS item_id,
                i.name AS item_name,
                COALESCE(p.name || ' / ', '') || i.name AS display_name,
                c.name AS category,
                m.name AS material,
                COALESCE(s.name, '') AS style,
                COALESCE(d.name, '') AS tier,
                COALESCE((
                    SELECT group_concat(DISTINCT ic.coverageName)
                    FROM ItemCoverage AS ic
                    WHERE ic.coverageId = i.coverageId
                ), '') AS coverage
            FROM Item AS i
            LEFT JOIN ParentItem AS p ON p.parentItemId = i.parentItemId
            JOIN Category AS c ON c.categoryId = i.categoryId
            JOIN Material AS m ON m.materialId = i.materialId
            LEFT JOIN Style AS s ON s.styleId = i.styleId
            LEFT JOIN DesignTier AS d
                ON d.tierId = COALESCE(s.tierId, i.tierId)
            WHERE
                ? = '%%'
                OR lower(i.name) LIKE lower(?)
                OR lower(COALESCE(p.name, '')) LIKE lower(?)
                OR lower(c.name) LIKE lower(?)
                OR lower(m.name) LIKE lower(?)
                OR lower(COALESCE(s.name, '')) LIKE lower(?)
                OR lower(COALESCE(d.name, '')) LIKE lower(?)
                OR CAST(i.itemId AS TEXT) LIKE ?
            ORDER BY c.name COLLATE NOCASE, display_name COLLATE NOCASE
            """,
            (pattern, pattern, pattern, pattern, pattern, pattern, pattern, pattern),
        ).fetchall()
    return [dict(row) for row in rows]


class InventoryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("KCD Armour & Clothing - Wardrobe")
        self.root.geometry("1180x760")
        self.root.minsize(940, 620)
        self.root.configure(bg=BACKGROUND)

        self.items = {}
        self.loadout = [None] * (GRID_ROWS * GRID_COLUMNS)
        self.selected_slot = 0
        self.selected_item_id = None
        self.slot_buttons = []

        self._configure_styles()
        self._build_interface()
        self.refresh_items()

    def _configure_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "TFrame",
            background=BACKGROUND,
        )
        style.configure(
            "Panel.TFrame",
            background=PANEL,
        )
        style.configure(
            "TLabel",
            background=BACKGROUND,
            foreground=TEXT,
            font=("TkDefaultFont", 10),
        )
        style.configure(
            "Panel.TLabel",
            background=PANEL,
            foreground=TEXT,
        )
        style.configure(
            "Title.TLabel",
            background=BACKGROUND,
            foreground=ACCENT,
            font=("TkDefaultFont", 18, "bold"),
        )
        style.configure(
            "Muted.TLabel",
            background=PANEL,
            foreground=MUTED_TEXT,
        )
        style.configure(
            "TButton",
            background="#3a4144",
            foreground=TEXT,
            padding=(12, 8),
            borderwidth=0,
        )
        style.map(
            "TButton",
            background=[("active", "#4b5357"), ("disabled", "#303437")],
            foreground=[("disabled", "#777872")],
        )
        style.configure(
            "Accent.TButton",
            background="#92763e",
            foreground="#111315",
            font=("TkDefaultFont", 10, "bold"),
        )
        style.map("Accent.TButton", background=[("active", ACCENT)])
        style.configure(
            "Treeview",
            background="#202426",
            fieldbackground="#202426",
            foreground=TEXT,
            rowheight=27,
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background="#343a3d",
            foreground=TEXT,
            font=("TkDefaultFont", 9, "bold"),
            padding=(6, 8),
        )
        style.map(
            "Treeview",
            background=[("selected", "#665737")],
            foreground=[("selected", "#ffffff")],
        )

    def _build_interface(self):
        header = ttk.Frame(self.root, padding=(22, 18, 22, 12))
        header.pack(fill="x")
        ttk.Label(header, text="WARDROBE", style="Title.TLabel").pack(
            side="left"
        )
        ttk.Label(
            header,
            text="ARMOUR & CLOTHING LOADOUT",
            foreground=MUTED_TEXT,
        ).pack(side="left", padx=(14, 0), pady=(5, 0))

        content = ttk.Frame(self.root, padding=(18, 8, 18, 18))
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=4, minsize=350)
        content.columnconfigure(1, weight=6, minsize=490)
        content.rowconfigure(0, weight=1)

        self._build_search_panel(content)
        self._build_loadout_panel(content)

    def _build_search_panel(self, parent):
        panel = ttk.Frame(parent, style="Panel.TFrame", padding=16)
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 9))
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(3, weight=1)

        ttk.Label(
            panel, text="ITEM DATABASE", style="Panel.TLabel"
        ).grid(row=0, column=0, sticky="w")
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(panel, textvariable=self.search_var)
        search_entry.grid(row=1, column=0, sticky="ew", pady=(10, 8))
        self.search_var.trace_add("write", self._on_search_changed)

        self.result_count = ttk.Label(
            panel, text="Loading items...", style="Muted.TLabel"
        )
        self.result_count.grid(row=2, column=0, sticky="w", pady=(0, 8))

        list_frame = ttk.Frame(panel, style="Panel.TFrame")
        list_frame.grid(row=3, column=0, sticky="nsew")
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.item_tree = ttk.Treeview(
            list_frame,
            columns=("category", "material"),
            show="tree headings",
            selectmode="browse",
        )
        self.item_tree.heading("#0", text="Item")
        self.item_tree.heading("category", text="Category")
        self.item_tree.heading("material", text="Material")
        self.item_tree.column("#0", width=195, minwidth=130)
        self.item_tree.column("category", width=100, minwidth=75)
        self.item_tree.column("material", width=85, minwidth=65)
        self.item_tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            list_frame, orient="vertical", command=self.item_tree.yview
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.item_tree.configure(yscrollcommand=scrollbar.set)
        self.item_tree.bind("<<TreeviewSelect>>", self._on_item_selected)
        self.item_tree.bind("<Double-1>", self._on_item_double_click)
        self.item_tree.bind("<Return>", self._on_item_double_click)

        self.add_button = ttk.Button(
            panel,
            text="ADD TO SELECTED SLOT",
            style="Accent.TButton",
            command=self.add_selected_item,
            state="disabled",
        )
        self.add_button.grid(row=4, column=0, sticky="ew", pady=(12, 0))

    def _build_loadout_panel(self, parent):
        panel = ttk.Frame(parent, style="Panel.TFrame", padding=16)
        panel.grid(row=0, column=1, sticky="nsew", padx=(9, 0))
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(panel, style="Panel.TFrame")
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        toolbar.columnconfigure(0, weight=1)
        ttk.Label(
            toolbar, text="YOUR LOADOUT", style="Panel.TLabel"
        ).grid(row=0, column=0, sticky="w")
        self.slot_status = ttk.Label(
            toolbar, text="", style="Muted.TLabel"
        )
        self.slot_status.grid(row=1, column=0, sticky="w", pady=(4, 0))
        ttk.Button(
            toolbar, text="Remove slot", command=self.remove_selected_slot
        ).grid(row=0, column=1, rowspan=2, padx=(8, 0))
        ttk.Button(
            toolbar, text="Clear loadout", command=self.clear_loadout
        ).grid(row=0, column=2, rowspan=2, padx=(8, 0))

        grid = ttk.Frame(panel, style="Panel.TFrame")
        grid.grid(row=1, column=0, sticky="nsew")
        for column in range(GRID_COLUMNS):
            grid.columnconfigure(column, weight=1, uniform="slot")
        for row in range(GRID_ROWS):
            grid.rowconfigure(row, weight=1, uniform="slot")

        for slot_index in range(GRID_ROWS * GRID_COLUMNS):
            button = tk.Button(
                grid,
                text="",
                command=lambda index=slot_index: self.select_slot(index),
                bg=SLOT_BACKGROUND,
                fg=TEXT,
                activebackground="#42494c",
                activeforeground=TEXT,
                disabledforeground=TEXT,
                relief="flat",
                bd=0,
                highlightthickness=2,
                highlightbackground="#3b4144",
                highlightcolor=ACCENT,
                wraplength=110,
                justify="center",
                font=("TkDefaultFont", 9),
            )
            button.grid(
                row=slot_index // GRID_COLUMNS,
                column=slot_index % GRID_COLUMNS,
                sticky="nsew",
                padx=4,
                pady=4,
                ipady=8,
            )
            self.slot_buttons.append(button)

        details = ttk.Frame(panel, style="Panel.TFrame", padding=(0, 12, 0, 0))
        details.grid(row=2, column=0, sticky="ew")
        details.columnconfigure(0, weight=1)
        ttk.Label(
            details, text="SELECTED ITEM", style="Muted.TLabel"
        ).grid(row=0, column=0, sticky="w")
        self.item_details = ttk.Label(
            details,
            text="Choose a slot, then search for an item to add.",
            style="Panel.TLabel",
            justify="left",
            wraplength=620,
        )
        self.item_details.grid(row=1, column=0, sticky="ew", pady=(5, 0))
        self._refresh_loadout()

    def refresh_items(self):
        try:
            results = search_items(DATABASE_PATH, self.search_var.get())
        except (OSError, sqlite3.Error) as error:
            self.result_count.configure(text="Could not load items")
            messagebox.showerror("Database error", str(error), parent=self.root)
            return

        for row in self.item_tree.get_children():
            self.item_tree.delete(row)
        self.items = {item["item_id"]: item for item in results}
        for item in results:
            self.item_tree.insert(
                "",
                "end",
                iid=str(item["item_id"]),
                text=item["display_name"],
                values=(item["category"], item["material"]),
            )
        self.result_count.configure(
            text=f"{len(results)} item{'s' if len(results) != 1 else ''} found"
        )
        self.selected_item_id = None
        self.add_button.configure(state="disabled")
        if not results:
            self.item_details.configure(text="No matching items.")

    def _on_search_changed(self, *_):
        self.refresh_items()

    def _on_item_selected(self, *_):
        selection = self.item_tree.selection()
        if not selection:
            return
        self.selected_item_id = int(selection[0])
        self.add_button.configure(state="normal")
        self._show_item_details(self.items[self.selected_item_id])

    def _on_item_double_click(self, *_):
        self.add_selected_item()

    def _show_item_details(self, item):
        details = [
            item["display_name"],
            f'{item["category"]}  |  {item["material"]}',
        ]
        if item["style"] or item["tier"]:
            details.append(
                " / ".join(value for value in (item["style"], item["tier"]) if value)
            )
        if item["coverage"]:
            details.append(f'Coverage: {item["coverage"].replace(",", ", ")}')
        self.item_details.configure(text="\n".join(details))

    def select_slot(self, slot_index):
        self.selected_slot = slot_index
        self._refresh_loadout()
        item = self.loadout[slot_index]
        if item:
            self._show_item_details(item)
        else:
            self.item_details.configure(
                text="Choose an item from the database, then add it to this slot."
            )

    def add_selected_item(self):
        if self.selected_item_id is None:
            return
        item = self.items.get(self.selected_item_id)
        if item is None:
            return
        current_item = self.loadout[self.selected_slot]
        if current_item and not messagebox.askyesno(
            "Replace item?",
            f"Replace {current_item['display_name']} in slot "
            f"{self.selected_slot + 1} with {item['display_name']}?",
            parent=self.root,
        ):
            return
        self.loadout[self.selected_slot] = item
        self._refresh_loadout()
        self._show_item_details(item)

    def remove_selected_slot(self):
        self.loadout[self.selected_slot] = None
        self._refresh_loadout()
        self.item_details.configure(text="Selected slot is empty.")

    def clear_loadout(self):
        if not any(self.loadout):
            return
        if not messagebox.askyesno(
            "Clear loadout",
            "Remove every item from the loadout?",
            parent=self.root,
        ):
            return
        self.loadout = [None] * (GRID_ROWS * GRID_COLUMNS)
        self._refresh_loadout()
        self.item_details.configure(text="Loadout cleared.")

    def _refresh_loadout(self):
        for index, (button, item) in enumerate(zip(self.slot_buttons, self.loadout)):
            if item:
                button.configure(
                    text=f"{index + 1:02}\n{item['category']}\n"
                    f"{item['display_name']}",
                    bg="#34312a",
                )
            else:
                button.configure(text=f"{index + 1:02}\nEmpty slot", bg=SLOT_BACKGROUND)
            button.configure(
                highlightbackground=ACCENT
                if index == self.selected_slot
                else "#3b4144"
            )
        self.slot_status.configure(
            text=f"Slot {self.selected_slot + 1} selected"
            + (" - occupied" if self.loadout[self.selected_slot] else " - empty")
        )


def main():
    root = tk.Tk()
    InventoryApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
