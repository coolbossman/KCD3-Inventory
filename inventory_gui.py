import tkinter as tk
from tkinter import messagebox, ttk

from inventory_data import (
    DATABASE_PATH,
    search_items,
)


GRID_ROWS = 7
GRID_COLUMNS = 3
BODY_SLOT_LAYOUT = {
    "head": (0, 1),
    "neck": (1, 1),
    "shoulders": (2, 0),
    "torso": (2, 1),
    "arms": (2, 2),
    "elbows": (3, 0),
    "waist": (3, 1),
    "forearms": (3, 2),
    "hands": (4, 0),
    "thighs": (4, 2),
    "knees": (5, 0),
    "legs": (5, 2),
    "feet": (6, 1),
}
BODY_SLOT_LABELS = {"torso": "Body"}
# These optional links are not represented in the database's dependent-item rows.
DEPENDENT_CATEGORIES_BY_PARENT = {
    "Cuirass": ("Faulds", "Culets", "Tassets"),
    "Helmet": ("Aventail",),
    "Spaulders": ("Besagew",),
}
DEPENDENT_PARENT_BY_CATEGORY = {
    category: parent
    for parent, categories in DEPENDENT_CATEGORIES_BY_PARENT.items()
    for category in categories
}
BACKGROUND = "#17191b"
PANEL = "#222629"
SLOT_BACKGROUND = "#2b3033"
ACCENT = "#c5a15b"
TEXT = "#e7e0d1"
MUTED_TEXT = "#a9a397"


class InventoryApp:
    def __init__(self, root, body_parts, variants_by_item, lookup_names):
        self.root = root
        self.root.title("KCD Armour & Clothing - Wardrobe")
        self.root.geometry("1260x920")
        self.root.minsize(1080, 760)
        self.root.configure(bg=BACKGROUND)

        self.items = {}
        self.all_items = search_items(DATABASE_PATH)
        self.variants_by_item = variants_by_item
        self.lookup_names = lookup_names
        self.body_parts = body_parts
        self.body_parts_by_id = {part["id"]: part for part in body_parts}
        self.loadout = {part["id"]: {} for part in body_parts}
        torso = next(
            (part for part in body_parts if part["name"].casefold() == "torso"),
            None,
        )
        self.selected_slot = (
            torso["id"] if torso else body_parts[0]["id"] if body_parts else None
        )
        self.selected_item_id = None
        self.selected_item = None
        self.selected_source = None
        self.selected_equipped_item = None
        self.selected_variant = None
        self.slot_buttons = {}
        self.dependent_selectors = []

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

        ttk.Label(
            panel, text="SELECTED ITEM", style="Muted.TLabel"
        ).grid(row=4, column=0, sticky="w", pady=(12, 4))
        self.item_details = ttk.Label(
            panel,
            text="Select an item to see its coverage details.",
            style="Panel.TLabel",
            justify="left",
            wraplength=360,
        )
        self.item_details.grid(row=5, column=0, sticky="ew")

        self.variant_frame = ttk.Frame(panel, style="Panel.TFrame")
        self.variant_frame.grid(row=6, column=0, sticky="ew", pady=(10, 0))
        for column in range(3):
            self.variant_frame.columnconfigure(column, weight=1)
        self.variant_vars = {
            "quality": tk.StringVar(),
            "thickness": tk.StringVar(),
            "colour": tk.StringVar(),
        }
        self.variant_combos = {}
        for column, (key, title) in enumerate(
            (("quality", "Quality"), ("thickness", "Thickness"), ("colour", "Colour"))
        ):
            ttk.Label(
                self.variant_frame, text=title, style="Muted.TLabel"
            ).grid(row=0, column=column, sticky="w", padx=(0, 5))
            combo = ttk.Combobox(
                self.variant_frame,
                textvariable=self.variant_vars[key],
                state="disabled",
                width=12,
            )
            combo.grid(row=1, column=column, sticky="ew", padx=(0, 5))
            combo.bind("<<ComboboxSelected>>", self._on_variant_changed)
            self.variant_combos[key] = combo

        self.dependent_frame = ttk.Frame(panel, style="Panel.TFrame")
        self.dependent_frame.grid(row=7, column=0, sticky="ew", pady=(10, 0))

        self.add_button = ttk.Button(
            panel,
            text="SELECT AN ITEM",
            style="Accent.TButton",
            command=self.add_selected_item,
            state="disabled",
        )
        self.add_button.grid(row=8, column=0, sticky="ew", pady=(12, 0))

    def _build_loadout_panel(self, parent):
        panel = ttk.Frame(parent, style="Panel.TFrame", padding=16)
        panel.grid(row=0, column=1, sticky="nsew", padx=(9, 0))
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(1, weight=2)

        toolbar = ttk.Frame(panel, style="Panel.TFrame")
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        toolbar.columnconfigure(0, weight=1)
        ttk.Label(
            toolbar, text="BODY LOADOUT", style="Panel.TLabel"
        ).grid(row=0, column=0, sticky="w")
        self.slot_status = ttk.Label(
            toolbar, text="", style="Muted.TLabel"
        )
        self.slot_status.grid(row=1, column=0, sticky="w", pady=(4, 0))
        ttk.Button(
            toolbar, text="Clear loadout", command=self.clear_loadout
        ).grid(row=0, column=2, rowspan=2, padx=(8, 0))

        grid = ttk.Frame(panel, style="Panel.TFrame")
        grid.grid(row=1, column=0, sticky="nsew")
        for column in range(GRID_COLUMNS):
            grid.columnconfigure(column, weight=1, uniform="slot")
        for row in range(GRID_ROWS):
            grid.rowconfigure(row, weight=1, uniform="slot")

        for part in self.body_parts:
            part_name = part["name"].casefold()
            row, column = BODY_SLOT_LAYOUT.get(
                part_name, (GRID_ROWS - 1, (part["sort_order"] - 1) % GRID_COLUMNS)
            )
            button = tk.Button(
                grid,
                text="",
                command=lambda part_id=part["id"]: self.select_slot(part_id),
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
                row=row,
                column=column,
                sticky="nsew",
                padx=4,
                pady=4,
                ipady=8,
            )
            self.slot_buttons[part["id"]] = button

        stats_panel = ttk.Frame(panel, style="Panel.TFrame")
        stats_panel.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        stats_panel.columnconfigure(0, weight=1)
        ttk.Label(
            stats_panel, text="DEFENCE BY BODY PART", style="Muted.TLabel"
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.defense_tree = ttk.Treeview(
            stats_panel,
            columns=("body_part", "stab", "slash", "bludgeon"),
            show="headings",
            height=6,
        )
        self.defense_tree.heading("body_part", text="Body part")
        self.defense_tree.heading("stab", text="Stab")
        self.defense_tree.heading("slash", text="Slash")
        self.defense_tree.heading("bludgeon", text="Bludgeon")
        self.defense_tree.column("body_part", width=150, stretch=True)
        for column in ("stab", "slash", "bludgeon"):
            self.defense_tree.column(column, width=80, anchor="center")
        self.defense_tree.grid(row=1, column=0, sticky="ew")
        defense_scrollbar = ttk.Scrollbar(
            stats_panel, orient="vertical", command=self.defense_tree.yview
        )
        defense_scrollbar.grid(row=1, column=1, sticky="ns")
        self.defense_tree.configure(yscrollcommand=defense_scrollbar.set)

        details = ttk.Frame(panel, style="Panel.TFrame", padding=(0, 12, 0, 0))
        details.grid(row=3, column=0, sticky="ew")
        details.columnconfigure(0, weight=1)
        ttk.Label(
            details, text="ITEMS IN SELECTED SLOT", style="Muted.TLabel"
        ).grid(row=0, column=0, sticky="w")
        self.slot_items = ttk.Treeview(
            details,
            columns=("layer", "item", "variant"),
            show="headings",
            height=3,
        )
        self.slot_items.heading("layer", text="Layer")
        self.slot_items.heading("item", text="Item")
        self.slot_items.heading("variant", text="Quality / Thickness / Colour")
        self.slot_items.column("layer", width=85, stretch=False)
        self.slot_items.column("item", width=190)
        self.slot_items.column("variant", width=230)
        self.slot_items.grid(row=1, column=0, sticky="ew", pady=(5, 0))
        self.slot_items.bind("<<TreeviewSelect>>", self._on_equipped_item_selected)
        ttk.Button(
            details,
            text="Remove selected item",
            command=self.remove_selected_item,
        ).grid(row=2, column=0, sticky="e", pady=(6, 0))

        self.coverage_details = ttk.Label(
            details,
            text="Coverage appears on the other body slots; equipment layers can overlap.",
            style="Muted.TLabel",
            wraplength=620,
        )
        self.coverage_details.grid(row=3, column=0, sticky="ew", pady=(7, 0))
        self._refresh_loadout()

    def refresh_items(self):
        query = self.search_var.get().strip().casefold()
        results = []
        for item in self.all_items:
            if item["anchor_part_id"] != self.selected_slot:
                continue
            if not self._item_is_available(item):
                continue
            searchable_text = " ".join(
                str(item[key])
                for key in (
                    "item_id",
                    "display_name",
                    "category",
                    "material",
                    "style",
                    "tier",
                    "layer",
                    "coverage_name",
                )
            ).casefold()
            if query and query not in searchable_text:
                continue
            results.append(item)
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
        self.selected_item = None
        self.selected_source = None
        self.selected_equipped_item = None
        self.selected_variant = None
        self._set_variant_controls(None)
        self._build_dependent_selectors(None)
        self.add_button.configure(state="disabled")
        self.add_button.configure(text="SELECT AN ITEM")
        if not results:
            self.item_details.configure(
                text="No compatible items match this search."
            )
        else:
            self._show_item_details(None)

    def _on_search_changed(self, *_):
        self.refresh_items()

    def _on_item_selected(self, *_):
        selection = self.item_tree.selection()
        if not selection:
            return
        self.selected_item_id = int(selection[0])
        item = self.items[self.selected_item_id]
        self.selected_item = item
        self.selected_source = "catalog"
        self.selected_equipped_item = None
        self._set_variant_controls(item)
        self._build_dependent_selectors(item)
        self._show_item_details(item)
        self._update_add_button()

    def _on_equipped_item_selected(self, *_):
        selection = self.slot_items.selection()
        if not selection or self.selected_slot is None:
            return
        item_id = int(selection[0])
        item = next(
            (
                item
                for item in self.loadout[self.selected_slot].values()
                if item["item_id"] == item_id
            ),
            None,
        )
        if item is None:
            return
        self.selected_item_id = item_id
        self.selected_item = item
        self.selected_source = "equipped"
        self.selected_equipped_item = item
        self._set_variant_controls(item, item.get("variant"))
        self._build_dependent_selectors(None)
        self._show_item_details(item)
        self._update_add_button()

    def _default_variant_for_item(self, item):
        variants = self.variants_by_item.get(item["item_id"], [])
        if not variants:
            return None
        return next(
            (variant for variant in variants if variant["quality_id"] == 4),
            variants[0],
        )

    def _selected_dependents(self):
        selected = []
        for variable, labels in self.dependent_selectors:
            item = labels.get(variable.get())
            if item is not None:
                selected.append(item)
        return selected

    def _on_item_double_click(self, *_):
        self.add_selected_item()

    def _set_variant_controls(self, item, selected_variant=None):
        self.selected_variant = None
        self.variant_option_ids = {}
        if item is None:
            for key, combo in self.variant_combos.items():
                self.variant_vars[key].set("")
                combo.configure(values=(), state="disabled")
            return

        variants = self.variants_by_item.get(item["item_id"], [])
        if not variants:
            for key, combo in self.variant_combos.items():
                self.variant_vars[key].set("")
                combo.configure(values=(), state="disabled")
            return

        keys = {
            "quality": "quality_id",
            "thickness": "thickness_id",
            "colour": "colour_id",
        }
        selected_ids = {}
        for key, variant_key in keys.items():
            available_ids = sorted({variant[variant_key] for variant in variants})
            labels = {
                f"{self.lookup_names[key][value]} (ID {value})": value
                for value in available_ids
            }
            self.variant_option_ids[key] = labels
            combo = self.variant_combos[key]
            combo.configure(values=tuple(labels), state="readonly")
            if selected_variant and selected_variant[variant_key] in available_ids:
                selected_ids[key] = selected_variant[variant_key]
            else:
                preferred = (
                    4
                    if key == "quality" and 4 in available_ids
                    else available_ids[0]
                )
                selected_ids[key] = preferred
            label = next(
                label for label, value in labels.items() if value == selected_ids[key]
            )
            self.variant_vars[key].set(label)

        self._update_selected_variant()

    def _update_selected_variant(self):
        if self.selected_item is None:
            self.selected_variant = None
            return
        selected_ids = {}
        for key in ("quality", "thickness", "colour"):
            selected_id = self.variant_option_ids.get(key, {}).get(
                self.variant_vars[key].get()
            )
            if selected_id is None:
                self.selected_variant = None
                self._show_item_details(self.selected_item)
                self._update_add_button()
                return
            selected_ids[key] = selected_id
        wanted = (
            selected_ids["quality"],
            selected_ids["thickness"],
            selected_ids["colour"],
        )
        self.selected_variant = next(
            (
                variant
                for variant in self.variants_by_item.get(
                    self.selected_item["item_id"], []
                )
                if (
                    variant["quality_id"],
                    variant["thickness_id"],
                    variant["colour_id"],
                )
                == wanted
            ),
            None,
        )
        self._show_item_details(self.selected_item)
        self._update_add_button()

    def _on_variant_changed(self, *_):
        self._update_selected_variant()

    def _build_dependent_selectors(self, parent_item):
        for child in self.dependent_frame.winfo_children():
            child.destroy()
        self.dependent_selectors = []
        if parent_item is None:
            return

        categories = DEPENDENT_CATEGORIES_BY_PARENT.get(parent_item["category"], ())
        candidates_by_category = {
            category: [
                item
                for item in self.all_items
                if item["category"] == category
                and item["anchor_part_id"] is not None
                and item["item_id"] in self.variants_by_item
            ]
            for category in categories
        }
        candidates_by_category = {
            category: candidates
            for category, candidates in candidates_by_category.items()
            if candidates
        }
        if not candidates_by_category:
            return

        ttk.Label(
            self.dependent_frame,
            text="OPTIONAL DEPENDENTS",
            style="Muted.TLabel",
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        for row, (category, candidates) in enumerate(
            candidates_by_category.items(), start=1
        ):
            labels = {
                f"{item['display_name']} (ID {item['item_id']})": item
                for item in candidates
            }
            variable = tk.StringVar(value="None")
            ttk.Label(
                self.dependent_frame, text=category, style="Panel.TLabel"
            ).grid(row=row, column=0, sticky="w", padx=(0, 8), pady=2)
            ttk.Combobox(
                self.dependent_frame,
                textvariable=variable,
                values=("None", *labels),
                state="readonly",
            ).grid(row=row, column=1, sticky="ew", pady=2)
            self.dependent_selectors.append((variable, labels))
        self.dependent_frame.columnconfigure(1, weight=1)

    def _show_item_details(self, item):
        if item is None:
            message = (
                "No matching items."
                if not self.items
                else "Select an item to see its coverage details."
            )
            self.item_details.configure(text=message)
            return
        details = [
            item["display_name"],
            f'{item["category"]}  |  {item["material"]}  |  {item["layer"]}',
            f'Coverage: {item["coverage_name"]} (ID {item["coverage_id"]})',
        ]
        if item["style"] or item["tier"]:
            details.append(
                " / ".join(value for value in (item["style"], item["tier"]) if value)
            )
        if item["coverage_parts"]:
            part_names = ", ".join(
                self._body_part_label(part["id"]) for part in item["coverage_parts"]
            )
            details.append(f"Covers: {part_names}")
            details.append(f'Place in: {self._body_part_label(item["anchor_part_id"])}')
        else:
            details.append("No body-part mapping; this item cannot be equipped.")
        if self.selected_variant is not None:
            variant = self.selected_variant
            details.extend(
                (
                    f"Price: {variant['price']:.1f} Gr  |  "
                    f"Durability: {variant['durability']:.1f}  |  "
                    f"Weight: {variant['massKg']:.2f} kg",
                    f"Defence: {variant['stabDef']:.1f} stab / "
                    f"{variant['slashDef']:.1f} slash / "
                    f"{variant['bludgeonDef']:.1f} bludgeon",
                )
            )
        else:
            details.append("No matching stats variant is available.")
        self.item_details.configure(text="\n".join(details))

    def select_slot(self, slot_index):
        self.selected_slot = slot_index
        self._refresh_loadout()
        self.refresh_items()

    def _body_part_label(self, part_id):
        part = self.body_parts_by_id[part_id]
        return BODY_SLOT_LABELS.get(part["name"].casefold(), part["name"])

    def _equipped_items(self):
        return [
            item
            for equipped in self.loadout.values()
            for item in equipped.values()
        ]

    def _find_equipped_parent(self, dependent_category):
        parent_category = DEPENDENT_PARENT_BY_CATEGORY.get(dependent_category)
        if parent_category is None:
            return None
        return next(
            (
                item
                for item in self._equipped_items()
                if item["category"] == parent_category
                and "dependent_parent_item_id" not in item
            ),
            None,
        )

    def _item_is_available(self, item):
        return (
            item["category"] not in DEPENDENT_PARENT_BY_CATEGORY
            or self._find_equipped_parent(item["category"]) is not None
        )

    def _update_add_button(self):
        item = self.selected_item
        if item is None:
            self.add_button.configure(state="disabled", text="SELECT AN ITEM")
        elif self.selected_variant is None:
            self.add_button.configure(
                state="disabled", text="NO STATS VARIANT AVAILABLE"
            )
        elif self.selected_source == "equipped":
            self.add_button.configure(
                state="normal", text="APPLY VARIANT"
            )
        elif item["anchor_part_id"] is None:
            self.add_button.configure(
                state="disabled", text="NO BODY SLOT MAPPED"
            )
        elif any(
            equipped["item_id"] == item["item_id"]
            for equipped in self._equipped_items()
        ):
            self.add_button.configure(
                state="disabled", text="ALREADY EQUIPPED"
            )
        elif not self._item_is_available(item):
            self.add_button.configure(
                state="disabled", text="ADD A PARENT ITEM FIRST"
            )
        elif item["anchor_part_id"] != self.selected_slot:
            target = self._body_part_label(item["anchor_part_id"]).upper()
            self.add_button.configure(
                state="disabled", text=f"SELECT {target} SLOT"
            )
        else:
            target = self._body_part_label(item["anchor_part_id"]).upper()
            self.add_button.configure(
                state="normal", text=f"ADD TO {target}"
            )

    def add_selected_item(self):
        if self.selected_item is None or self.selected_variant is None:
            return
        if self.selected_source == "equipped":
            self.selected_equipped_item["variant"] = self.selected_variant
            self._refresh_loadout()
            self._show_item_details(self.selected_equipped_item)
            return
        item = self.selected_item
        if item["anchor_part_id"] is None:
            return
        if self.selected_slot != item["anchor_part_id"]:
            return
        dependent_parent = self._find_equipped_parent(item["category"])
        if (
            item["category"] in DEPENDENT_PARENT_BY_CATEGORY
            and dependent_parent is None
        ):
            return
        if any(
            equipped["item_id"] == item["item_id"]
            for equipped in self._equipped_items()
        ):
            return
        if not self._equip_item(item, dependent_parent, self.selected_variant):
            return
        if item["category"] in DEPENDENT_CATEGORIES_BY_PARENT:
            for dependent_item in self._selected_dependents():
                self._equip_item(
                    dependent_item,
                    item,
                    self._default_variant_for_item(dependent_item),
                )
        self.refresh_items()

    def _equip_item(self, item, dependent_parent=None, variant=None):
        slot_id = item["anchor_part_id"]
        if slot_id is None or slot_id not in self.loadout or variant is None:
            return False
        layer_id = item["layer_id"]
        current_item = self.loadout[slot_id].get(layer_id)
        if current_item and current_item["item_id"] != item["item_id"]:
            if not messagebox.askyesno(
                "Replace item?",
                f"Replace {current_item['display_name']} in "
                f"{item['layer']} with {item['display_name']}?",
                parent=self.root,
            ):
                return False
        if current_item:
            self._remove_equipped_item(current_item)
        equipped_item = dict(item)
        equipped_item["variant"] = variant
        if dependent_parent is not None:
            equipped_item["dependent_parent_item_id"] = dependent_parent["item_id"]
        self.loadout[slot_id][layer_id] = equipped_item
        self._refresh_loadout()
        return True

    def _remove_equipped_item(self, removed_item):
        for equipped in self.loadout.values():
            for layer_id, item in list(equipped.items()):
                if item["item_id"] == removed_item["item_id"]:
                    del equipped[layer_id]
        if "dependent_parent_item_id" not in removed_item:
            for equipped in self.loadout.values():
                for layer_id, item in list(equipped.items()):
                    if item.get("dependent_parent_item_id") == removed_item["item_id"]:
                        del equipped[layer_id]

    def remove_selected_item(self):
        selection = self.slot_items.selection()
        if not selection or self.selected_slot is None:
            return
        item_id = int(selection[0])
        for item in self.loadout[self.selected_slot].values():
            if item["item_id"] == item_id:
                self._remove_equipped_item(item)
                break
        self._refresh_loadout()
        self.refresh_items()

    def clear_loadout(self):
        if not any(self.loadout.values()):
            return
        if not messagebox.askyesno(
            "Clear loadout",
            "Remove every item from the loadout?",
            parent=self.root,
        ):
            return
        self.loadout = {part["id"]: {} for part in self.body_parts}
        self._refresh_loadout()
        self.refresh_items()

    def _refresh_loadout(self):
        for part in self.body_parts:
            part_id = part["id"]
            button = self.slot_buttons[part_id]
            local_items = sorted(
                self.loadout[part_id].values(), key=lambda item: item["layer_id"]
            )
            covering_items = self._items_covering(part_id)
            label = self._body_part_label(part_id).upper()
            lines = [label]
            lines.extend(
                f'{item["layer"]}: {item["display_name"]}'
                for item in local_items
            )
            if covering_items:
                lines.append(
                    f"Covered: {', '.join(item['display_name'] for item in covering_items)}"
                )
            button.configure(
                text="\n".join(lines),
                bg="#34312a"
                if local_items
                else "#2b3634"
                if covering_items
                else SLOT_BACKGROUND,
            )
            button.configure(
                highlightbackground=ACCENT
                if part_id == self.selected_slot
                else "#3b4144"
            )
        if self.selected_slot is None:
            self.slot_status.configure(text="No body slots found")
            return
        part_name = self._body_part_label(self.selected_slot)
        local_items = self.loadout[self.selected_slot]
        self.slot_status.configure(
            text=f"{part_name} selected - {len(local_items)} layer(s) equipped"
        )
        for row in self.slot_items.get_children():
            self.slot_items.delete(row)
        for item in sorted(local_items.values(), key=lambda value: value["layer_id"]):
            self.slot_items.insert(
                "",
                "end",
                iid=str(item["item_id"]),
                values=(
                    item["layer"],
                    item["display_name"],
                    self._variant_display_text(item.get("variant")),
                ),
            )
        covering_items = self._items_covering(self.selected_slot)
        if covering_items:
            covering_names = ", ".join(
                item["display_name"] for item in covering_items
            )
            self.coverage_details.configure(
                text=f"Covered by: {covering_names}. Other equipment layers remain available."
            )
        else:
            self.coverage_details.configure(
                text="No equipped item covers this body slot. Other equipment layers can overlap."
            )
        self._refresh_defense_stats()

    def _variant_display_text(self, variant):
        if variant is None:
            return "No stats"
        return " / ".join(
            (
                self.lookup_names["quality"][variant["quality_id"]],
                self.lookup_names["thickness"][variant["thickness_id"]],
                self.lookup_names["colour"][variant["colour_id"]],
            )
        )

    def _refresh_defense_stats(self):
        totals = {
            part["id"]: {"stabDef": 0.0, "slashDef": 0.0, "bludgeonDef": 0.0}
            for part in self.body_parts
        }
        for item in self._equipped_items():
            variant = item.get("variant")
            if variant is None:
                continue
            for part in item["coverage_parts"]:
                stats = totals.get(part["id"])
                if stats is None:
                    continue
                for column in ("stabDef", "slashDef", "bludgeonDef"):
                    stats[column] += variant[column]

        for row in self.defense_tree.get_children():
            self.defense_tree.delete(row)
        for part in self.body_parts:
            stats = totals[part["id"]]
            self.defense_tree.insert(
                "",
                "end",
                iid=str(part["id"]),
                values=(
                    self._body_part_label(part["id"]),
                    *(f"{stats[column]:.1f}" for column in ("stabDef", "slashDef", "bludgeonDef")),
                ),
            )

    def _items_covering(self, part_id):
        return [
            item
            for equipped in self.loadout.values()
            for item in equipped.values()
            if part_id in {part["id"] for part in item["coverage_parts"]}
            and item["anchor_part_id"] != part_id
        ]


