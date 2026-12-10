import tkinter as tk
from functools import partial
from tkinter import ttk


WEAPON_BELT_SLOTS = (
    {"id": "main_hand", "label": "Main hand", "accepts": ("weapon",)},
    {"id": "off_hand", "label": "Off hand", "accepts": ("shield",)},
    {"id": "ranged", "label": "Ranged weapon", "accepts": ("ranged",)},
    {"id": "quiver", "label": "Quiver", "accepts": ("quiver",)},
    {"id": "belt", "label": "Belt", "accepts": ("belt",)},
    {"id": "left_pouch", "label": "Left belt pouch", "accepts": ("pouch",)},
    {"id": "right_pouch", "label": "Right belt pouch", "accepts": ("pouch",)},
)

WEAPON_BELT_ITEMS = (
    {
        "id": "longsword",
        "name": "Longsword",
        "type": "weapon",
        "damage": 18.0,
        "reach": 95,
        "weight": 2.4,
        "description": "Two-handed-capable sword for long-reach melee combat.",
    },
    {
        "id": "shortsword",
        "name": "Shortsword",
        "type": "weapon",
        "damage": 14.0,
        "reach": 70,
        "weight": 1.3,
        "description": "Compact one-handed sword.",
    },
    {
        "id": "hunting_sword",
        "name": "Hunting sword",
        "type": "weapon",
        "damage": 13.0,
        "reach": 72,
        "weight": 1.1,
        "description": "Light sidearm suited to travel and hunting.",
    },
    {
        "id": "hand_axe",
        "name": "Hand axe",
        "type": "weapon",
        "damage": 17.0,
        "reach": 63,
        "weight": 1.8,
        "description": "Short-reach cutting weapon.",
    },
    {
        "id": "mace",
        "name": "Mace",
        "type": "weapon",
        "damage": 16.0,
        "reach": 60,
        "weight": 2.2,
        "description": "Blunt one-handed weapon.",
    },
    {
        "id": "warhammer",
        "name": "Warhammer",
        "type": "weapon",
        "damage": 19.0,
        "reach": 68,
        "weight": 2.7,
        "description": "Heavy blunt weapon with greater reach.",
    },
    {
        "id": "buckler",
        "name": "Buckler",
        "type": "shield",
        "damage": 0.0,
        "reach": 0,
        "weight": 1.0,
        "description": "Small off-hand shield.",
    },
    {
        "id": "heater_shield",
        "name": "Heater shield",
        "type": "shield",
        "damage": 0.0,
        "reach": 0,
        "weight": 3.2,
        "description": "Larger shield for defensive use.",
    },
    {
        "id": "hunting_bow",
        "name": "Hunting bow",
        "type": "ranged",
        "damage": 16.0,
        "reach": 0,
        "weight": 1.6,
        "description": "A lighter bow for ranged attacks.",
    },
    {
        "id": "war_bow",
        "name": "War bow",
        "type": "ranged",
        "damage": 23.0,
        "reach": 0,
        "weight": 2.1,
        "description": "A stronger bow requiring more strength.",
    },
    {
        "id": "crossbow",
        "name": "Crossbow",
        "type": "ranged",
        "damage": 27.0,
        "reach": 0,
        "weight": 3.8,
        "description": "A powerful ranged weapon with a slower reload.",
    },
    {
        "id": "arrow_quiver",
        "name": "Arrow quiver",
        "type": "quiver",
        "damage": 0.0,
        "reach": 0,
        "weight": 0.6,
        "description": "Carries arrows for bows.",
    },
    {
        "id": "bolt_quiver",
        "name": "Bolt quiver",
        "type": "quiver",
        "damage": 0.0,
        "reach": 0,
        "weight": 0.7,
        "description": "Carries bolts for crossbows.",
    },
    {
        "id": "leather_belt",
        "name": "Leather belt",
        "type": "belt",
        "damage": 0.0,
        "reach": 0,
        "weight": 0.4,
        "description": "A practical belt with room for equipment.",
    },
    {
        "id": "reinforced_belt",
        "name": "Reinforced belt",
        "type": "belt",
        "damage": 0.0,
        "reach": 0,
        "weight": 0.7,
        "description": "A sturdier belt for carrying heavier gear.",
    },
    {
        "id": "small_pouch",
        "name": "Small pouch",
        "type": "pouch",
        "damage": 0.0,
        "reach": 0,
        "weight": 0.2,
        "description": "A small utility pouch.",
    },
    {
        "id": "medicine_pouch",
        "name": "Medicine pouch",
        "type": "pouch",
        "damage": 0.0,
        "reach": 0,
        "weight": 0.3,
        "description": "A pouch reserved for medicine and consumables.",
    },
)

ITEMS_BY_ID = {item["id"]: item for item in WEAPON_BELT_ITEMS}
SLOTS_BY_ID = {slot["id"]: slot for slot in WEAPON_BELT_SLOTS}


def validate_weapon_belt_loadout(equipment):
    if not isinstance(equipment, dict):
        raise ValueError("Weapon/belt equipment must be an object.")
    validated = {}
    for slot_id, item_id in equipment.items():
        if not isinstance(slot_id, str):
            raise ValueError("A weapon/belt slot has an invalid ID.")
        slot = SLOTS_BY_ID.get(slot_id)
        if slot is None:
            raise ValueError(f"Unknown weapon/belt slot: {slot_id}")
        if item_id is None:
            continue
        if not isinstance(item_id, str):
            raise ValueError(f"{slot['label']} has an invalid item ID.")
        item = ITEMS_BY_ID.get(item_id)
        if item is None:
            raise ValueError(f"Unknown weapon/belt item: {item_id}")
        if item["type"] not in slot["accepts"]:
            raise ValueError(
                f"{item['name']} cannot be equipped in {slot['label']}."
            )
        validated[slot_id] = item_id
    return validated


class WeaponBeltPanel:
    def __init__(self, parent, equipment, on_change, font_family):
        self.equipment = equipment
        self.on_change = on_change
        self.font_family = font_family
        self.frame = ttk.Frame(parent, style="Panel.TFrame", padding=18)
        self.frame.columnconfigure(0, weight=3)
        self.frame.columnconfigure(1, weight=2)
        self.frame.rowconfigure(1, weight=1)

        ttk.Label(
            self.frame,
            text="WEAPONS & BELT",
            style="Panel.TLabel",
            font=(self.font_family, 16, "bold"),
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            self.frame,
            text="Built-in sample gear; these estimates are not database stats.",
            style="Muted.TLabel",
        ).grid(row=0, column=1, sticky="e")

        catalogue = ttk.Frame(self.frame, style="Panel.TFrame")
        catalogue.grid(row=1, column=0, sticky="nsew", padx=(0, 10), pady=(12, 0))
        catalogue.columnconfigure(0, weight=1)
        catalogue.rowconfigure(1, weight=1)
        self.item_tree = ttk.Treeview(
            catalogue,
            columns=("type", "damage", "reach", "weight"),
            show="tree headings",
            selectmode="browse",
        )
        self.item_tree.heading(
            "#0",
            text="Equipment",
            command=partial(self._sort_items, "#0"),
        )
        for column, heading in (
            ("type", "Type"),
            ("damage", "Damage"),
            ("reach", "Reach"),
            ("weight", "kg"),
        ):
            self.item_tree.heading(
                column,
                text=heading,
                command=partial(self._sort_items, column),
            )
        self.item_tree.column("#0", width=220, minwidth=140)
        self.item_tree.column("type", width=100, minwidth=80)
        self.item_tree.column("damage", width=80, anchor="e")
        self.item_tree.column("reach", width=70, anchor="e")
        self.item_tree.column("weight", width=70, anchor="e")
        self.search_var = tk.StringVar()
        search_bar = ttk.Frame(catalogue, style="Panel.TFrame")
        search_bar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        search_bar.columnconfigure(1, weight=1)
        ttk.Label(search_bar, text="Search", style="Muted.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
            padx=(0, 8),
        )
        ttk.Entry(search_bar, textvariable=self.search_var).grid(
            row=0,
            column=1,
            sticky="ew",
        )
        self.search_var.trace_add("write", self._render_items)
        self._sort_state = {}
        self._render_items()
        self.item_tree.bind("<<TreeviewSelect>>", self._show_item_details)
        self.item_tree.bind("<ButtonPress-1>", self._start_drag)
        self.item_tree.bind("<ButtonRelease-1>", self._finish_drag)
        self.item_tree.grid(row=1, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            catalogue,
            orient="vertical",
            command=self.item_tree.yview,
        )
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.item_tree.configure(yscrollcommand=scrollbar.set)
        self.item_details = ttk.Label(
            catalogue,
            text="Select a sample item to view its description.",
            style="Muted.TLabel",
            wraplength=500,
            justify="left",
        )
        self.item_details.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        slots_frame = ttk.Frame(self.frame, style="Panel.TFrame")
        slots_frame.grid(row=1, column=1, sticky="nsew", pady=(12, 0))
        slots_frame.columnconfigure(1, weight=1)
        ttk.Label(
            slots_frame,
            text="EQUIPPED WEAPON & BELT SLOTS",
            style="Muted.TLabel",
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        ttk.Label(
            slots_frame,
            text="Drag an item here or choose it from the dropdown.",
            style="Muted.TLabel",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 6))
        self.slot_vars = {}
        self.slot_options = {}
        for row, slot in enumerate(WEAPON_BELT_SLOTS, start=2):
            variable = tk.StringVar()
            combo = ttk.Combobox(
                slots_frame,
                textvariable=variable,
                state="readonly",
            )
            combo.slot_id = slot["id"]
            combo.grid(row=row, column=1, sticky="ew", pady=3)
            combo.bind(
                "<<ComboboxSelected>>",
                partial(self._on_slot_changed, slot["id"]),
            )
            slot_label = ttk.Label(
                slots_frame,
                text=slot["label"],
                style="Panel.TLabel",
            )
            slot_label.slot_id = slot["id"]
            slot_label.grid(row=row, column=0, sticky="w", padx=(0, 8))
            self.slot_vars[slot["id"]] = variable
            compatible = [
                item for item in WEAPON_BELT_ITEMS
                if item["type"] in slot["accepts"]
            ]
            labels = {"Empty": None}
            labels.update({item["name"]: item["id"] for item in compatible})
            self.slot_options[slot["id"]] = labels
            combo.configure(values=tuple(labels))
        self.set_equipment(equipment)

    def _render_items(self, *_):
        query = self.search_var.get().casefold().strip()
        for child in self.item_tree.get_children():
            self.item_tree.delete(child)
        groups = {}
        for item in WEAPON_BELT_ITEMS:
            if query and query not in " ".join(
                (
                    item["name"],
                    item["type"],
                    item["description"],
                    str(item["damage"]),
                    str(item["reach"]),
                    str(item["weight"]),
                )
            ).casefold():
                continue
            group = item["type"]
            if group not in groups:
                groups[group] = self.item_tree.insert(
                    "",
                    "end",
                    iid=f"group:{group}",
                    text=group.replace("_", " ").title(),
                    open=True,
                )
            self.item_tree.insert(
                groups[group],
                "end",
                iid=item["id"],
                text=item["name"],
                values=(
                    group.replace("_", " ").title(),
                    f"{item['damage']:.1f}" if item["damage"] else "N/A",
                    str(item["reach"]) if item["reach"] else "N/A",
                    f"{item['weight']:.1f}",
                ),
            )

    def _sort_items(self, column):
        reverse = self._sort_state.get(column, False)
        self._sort_state[column] = not reverse
        indices = {
            "#0": lambda item: item["name"].casefold(),
            "type": lambda item: item["type"].casefold(),
            "damage": lambda item: item["damage"],
            "reach": lambda item: item["reach"],
            "weight": lambda item: item["weight"],
        }
        for group in self.item_tree.get_children():
            children = list(self.item_tree.get_children(group))
            children.sort(
                key=lambda item_id: indices[column](ITEMS_BY_ID[item_id]),
                reverse=reverse,
            )
            for index, item_id in enumerate(children):
                self.item_tree.move(item_id, group, index)

    def _start_drag(self, event):
        item_id = self.item_tree.identify_row(event.y)
        self.drag_item_id = item_id if item_id in ITEMS_BY_ID else None
        if self.drag_item_id:
            self.item_tree.selection_set(self.drag_item_id)

    def _finish_drag(self, event):
        item_id = getattr(self, "drag_item_id", None)
        self.drag_item_id = None
        if item_id is None:
            return
        target = self.frame.winfo_containing(event.x_root, event.y_root)
        while target is not None and not hasattr(target, "slot_id"):
            target = getattr(target, "master", None)
        if target is not None:
            self._equip_item(target.slot_id, item_id)

    def _show_item_details(self, *_):
        selection = self.item_tree.selection()
        if not selection or selection[0] not in ITEMS_BY_ID:
            return
        item = ITEMS_BY_ID[selection[0]]
        self.item_details.configure(
            text=(
                f"{item['name']} - {item['description']}\n"
                f"Sample damage {item['damage']:.1f}, reach {item['reach']}, "
                f"weight {item['weight']:.1f} kg."
            )
        )

    def _on_slot_changed(self, slot_id, *_):
        labels = self.slot_options[slot_id]
        selected = labels.get(self.slot_vars[slot_id].get())
        self._equip_item(slot_id, selected)

    def _equip_item(self, slot_id, item_id):
        if item_id is not None:
            slot = SLOTS_BY_ID[slot_id]
            item = ITEMS_BY_ID[item_id]
            if item["type"] not in slot["accepts"]:
                return
            self.equipment[slot_id] = item_id
        else:
            self.equipment.pop(slot_id, None)
        self.set_equipment(self.equipment)
        self.on_change(dict(self.equipment))

    def set_equipment(self, equipment):
        self.equipment = validate_weapon_belt_loadout(equipment)
        for slot_id, variable in self.slot_vars.items():
            item_id = self.equipment.get(slot_id)
            item_name = ITEMS_BY_ID[item_id]["name"] if item_id else "Empty"
            variable.set(item_name)
