import json
import math
import re
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, font as tkfont
from tkinter import messagebox, ttk

from PIL import Image, ImageColor, ImageDraw, ImageOps, ImageTk

from Code.app_paths import APP_DIRECTORY
from Code.app_settings import DEFAULT_SETTINGS, save_settings
from Code.icon_mapping import (
    MAPPING_VERSION,
    load_icon_name_mappings,
)
from Code.inventory_data import (
    DATABASE_PATH,
    load_item_stats,
    search_items,
)
from Code.weapon_belt import (
    WeaponBeltPanel,
    validate_weapon_belt_loadout,
)


GRID_ROWS = 7
GRID_COLUMNS = 3
ICON_SIZE = 64
ICON_DIRECTORY = APP_DIRECTORY / "icons"
ICON_PLACEHOLDER_COLOUR = "#2b3033"
QUALITY_COLOURS = {
    1: "#9b6a3e",
    2: "#b17c3d",
    3: "#c5a34d",
    4: "#dfbf5b",
    5: "#f2dc78",
}
QUALITY_COMBO_COLOURS = {
    1: "#30271f",
    2: "#383020",
    3: "#403921",
    4: "#474023",
    5: "#504727",
}
COLOUR_SWATCHES = {
    "ecru": "#c2b280",
    "mouse gray": "#7d7d78",
    "hardwick white": "#eeeBDD",
    "suede": "#a07350",
    "beaver": "#9f8170",
    "outer space": "#414a4c",
    "lead": "#6b7376",
    "sand": "#c2b280",
    "hunter green": "#355e3b",
    "copper": "#b87333",
    "auburn": "#a52a2a",
    "mocha": "#967969",
    "field drab": "#6c541e",
    "burgundy": "#800020",
    "moss green": "#8a9a5b",
    "camel": "#c19a6b",
    "wine": "#722f37",
    "warm white": "#f5f5dc",
    "titanium": "#878681",
    "chocolate brown": "#7b3f00",
    "caramel": "#af6e4d",
    "taupe": "#483c32",
    "tuscan red": "#7c3030",
    "fawn": "#e5aa70",
    "jet": "#343434",
    "mole": "#786d5f",
    "coffee": "#6f4e37",
    "rust": "#b7410e",
    "mud": "#70543e",
    "sage": "#bcb88a",
    "charcoal": "#36454f",
    "granite gray": "#676767",
    "umber": "#635147",
    "gunmetal": "#2a3439",
    "davy gray": "#555555",
    "army green": "#4b5320",
    "oak": "#806641",
    "crocodile": "#5d5c3c",
    "dark lava": "#483c32",
    "wenge": "#645452",
    "bole": "#79443b",
    "marengo": "#4c5866",
    "barn red": "#7c0a02",
    "silver half dollar": "#c0c0c0",
    "ink": "#1a1a1a",
    "burnt umber": "#8a3324",
    "cadet": "#536872",
    "café au lait": "#a67b5b",
    "cinnabar": "#e34234",
    "copper harbor": "#b87333",
    "drab": "#967117",
    "federal blue": "#2c3e50",
    "flint": "#6f6a61",
    "forest green": "#228b22",
    "griege": "#bdb6a3",
    "mustard": "#ffdb58",
    "myrtle": "#21421e",
    "navy blue": "#000080",
    "nickel": "#727472",
    "nougat": "#b48a6b",
    "ochre": "#cc7722",
    "raw umber": "#826644",
    "stone blue": "#819ea8",
    "tobacco": "#715c3a",
    "walnut": "#773f1a",
    "warm gray": "#978b82",
    "bronze": "#cd7f32",
    "dark brown": "#654321",
    "dark slate blue": "#483d8b",
    "midnight": "#191970",
    "olive drab": "#6b8e23",
    "peanut": "#795c34",
    "sepia": "#704214",
    "dusty rose": "#dcae96",
    "saddle brown": "#8b4513",
    "cobalt blue": "#0047ab",
}
GOTHIC_FONT_PREFERENCES = (
    "UnifrakturCook",
    "UnifrakturMaguntia",
    "Old English Text MT",
    "Blackletter",
    "Gothic",
    "KaTeX_Fraktur",
    "Noto Serif",
    "DejaVu Serif",
    "Ubuntu",
    "Inconsolata",
    "Source Code Pro",
    "DejaVu Sans Mono",
    "Noto Sans",
)
OUTFIT_COUNT = 5
OUTFIT_FILE_VERSION = 1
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
THEMES = {
    "dark": {
        "background": "#17191b",
        "panel": "#222629",
        "slot": "#2b3033",
        "accent": "#c5a15b",
        "text": "#e7e0d1",
        "muted": "#a9a397",
        "button": "#3a4144",
        "button_active": "#4b5357",
        "button_disabled": "#303437",
        "accent_background": "#92763e",
        "accent_foreground": "#111315",
        "tree": "#202426",
        "tree_heading": "#343a3d",
        "tree_selected": "#665737",
        "slot_active": "#34312a",
        "slot_covered": "#2b3634",
        "slot_idle": "#3b4144",
        "icon_border": "#596064",
    },
    "steel": {
        "background": "#111923",
        "panel": "#1c2a38",
        "slot": "#263746",
        "accent": "#66b8c8",
        "text": "#e3edf3",
        "muted": "#9eb1bf",
        "button": "#2d4252",
        "button_active": "#39576a",
        "button_disabled": "#202e39",
        "accent_background": "#4e9bac",
        "accent_foreground": "#081418",
        "tree": "#182430",
        "tree_heading": "#29404f",
        "tree_selected": "#246779",
        "slot_active": "#344b58",
        "slot_covered": "#263e3a",
        "slot_idle": "#3b4144",
        "icon_border": "#597583",
    },
}
BACKGROUND = THEMES["dark"]["background"]
PANEL = THEMES["dark"]["panel"]
SLOT_BACKGROUND = THEMES["dark"]["slot"]
ACCENT = THEMES["dark"]["accent"]
TEXT = THEMES["dark"]["text"]
MUTED_TEXT = THEMES["dark"]["muted"]
BUTTON_BACKGROUND = THEMES["dark"]["button"]
BUTTON_ACTIVE_BACKGROUND = THEMES["dark"]["button_active"]
BUTTON_DISABLED_BACKGROUND = THEMES["dark"]["button_disabled"]
ACCENT_BACKGROUND = THEMES["dark"]["accent_background"]
ACCENT_FOREGROUND = THEMES["dark"]["accent_foreground"]
TREE_BACKGROUND = THEMES["dark"]["tree"]
TREE_HEADING_BACKGROUND = THEMES["dark"]["tree_heading"]
TREE_SELECTED_BACKGROUND = THEMES["dark"]["tree_selected"]
SLOT_ACTIVE_BACKGROUND = THEMES["dark"]["slot_active"]
SLOT_COVERED_BACKGROUND = THEMES["dark"]["slot_covered"]
SLOT_IDLE_BACKGROUND = THEMES["dark"]["slot_idle"]
ICON_BORDER = THEMES["dark"]["icon_border"]


def configure_theme(theme):
    if theme not in THEMES:
        raise ValueError(f"Unknown GUI theme: {theme}")
    palette = THEMES[theme]
    globals().update(
        {
            "BACKGROUND": palette["background"],
            "PANEL": palette["panel"],
            "SLOT_BACKGROUND": palette["slot"],
            "ACCENT": palette["accent"],
            "TEXT": palette["text"],
            "MUTED_TEXT": palette["muted"],
            "BUTTON_BACKGROUND": palette["button"],
            "BUTTON_ACTIVE_BACKGROUND": palette["button_active"],
            "BUTTON_DISABLED_BACKGROUND": palette["button_disabled"],
            "ACCENT_BACKGROUND": palette["accent_background"],
            "ACCENT_FOREGROUND": palette["accent_foreground"],
            "TREE_BACKGROUND": palette["tree"],
            "TREE_HEADING_BACKGROUND": palette["tree_heading"],
            "TREE_SELECTED_BACKGROUND": palette["tree_selected"],
            "SLOT_ACTIVE_BACKGROUND": palette["slot_active"],
            "SLOT_COVERED_BACKGROUND": palette["slot_covered"],
            "SLOT_IDLE_BACKGROUND": palette["slot_idle"],
            "ICON_BORDER": palette["icon_border"],
            "ICON_PLACEHOLDER_COLOUR": palette["slot"],
        }
    )


class InventoryApp:
    def __init__(self, root, body_parts, variants_by_item, lookup_names, settings=None):
        self.root = root
        self.settings = settings or DEFAULT_SETTINGS.copy()
        self.root.title("KCD Armour & Clothing - Wardrobe")
        self.root.configure(bg=BACKGROUND)

        self.items = {}
        self.all_items = search_items(DATABASE_PATH)
        self.all_items_by_id = {
            item["item_id"]: item for item in self.all_items
        }
        self.variants_by_item = variants_by_item
        self.lookup_names = lookup_names
        self.icon_images = {}
        self.icon_paths_by_name = None
        self.icon_asset_paths_by_item = None
        self.icon_name_mapping = None
        self.icon_overrides = None
        self.placeholder_icon = None
        self.icon_errors = {}
        self.catalog_sort_values = {}
        self.catalog_sort_column = None
        self.catalog_sort_reverse = False
        self.body_parts = body_parts
        self.body_parts_by_id = {part["id"]: part for part in body_parts}
        self.outfits = [
            {
                "name": f"Outfit {index + 1}",
                "loadout": {part["id"]: {} for part in body_parts},
                "weapons": {},
            }
            for index in range(OUTFIT_COUNT)
        ]
        self.active_outfit = 0
        self.loadout = self.outfits[0]["loadout"]
        self.weapon_loadout = self.outfits[0]["weapons"]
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
        self.slot_widgets = {}
        self.dependent_selectors = []
        self.catalog_variant_items = {}
        self.drag_data = None
        self.drag_origin = None
        self.drag_active = False
        self.slot_icon_refs = {}
        self.slot_hover_window = None
        self.slot_hover_after_id = None
        self.slot_hover_part_id = None
        self.icon_size = ICON_SIZE
        self.ui_scale = 1.0
        self.base_tk_scaling = float(self.root.tk.call("tk", "scaling"))
        self.resize_after_id = None

        self._configure_styles()
        self.placeholder_icon = self._create_placeholder_icon()
        self._build_interface()
        self._build_menubar()
        self._on_root_configure()
        self.refresh_items()

    def _configure_styles(self):
        available_fonts = {
            family.casefold(): family for family in tkfont.families(self.root)
        }
        default_font = tkfont.nametofont("TkDefaultFont")
        fallback_font = default_font.actual("family")
        if fallback_font.casefold() == "fixed":
            fallback_font = "Noto Sans"
        self.ui_font_family = next(
            (
                available_fonts[family.casefold()]
                for family in GOTHIC_FONT_PREFERENCES
                if family.casefold() in available_fonts
            ),
            fallback_font,
        )
        for font_name in tkfont.names(self.root):
            tkfont.nametofont(font_name).configure(family=self.ui_font_family)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", font=(self.ui_font_family, 10))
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
            font=(self.ui_font_family, 10),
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
            font=(self.ui_font_family, 18, "bold"),
        )
        style.configure(
            "Muted.TLabel",
            background=PANEL,
            foreground=MUTED_TEXT,
        )
        style.configure(
            "TButton",
            background=BUTTON_BACKGROUND,
            foreground=TEXT,
            padding=(12, 8),
            borderwidth=0,
        )
        style.map(
            "TButton",
            background=[
                ("active", BUTTON_ACTIVE_BACKGROUND),
                ("disabled", BUTTON_DISABLED_BACKGROUND),
            ],
            foreground=[("disabled", "#777872")],
        )
        style.configure(
            "Accent.TButton",
            background=ACCENT_BACKGROUND,
            foreground=ACCENT_FOREGROUND,
            font=(self.ui_font_family, 10, "bold"),
        )
        style.map("Accent.TButton", background=[("active", ACCENT)])
        style.configure(
            "Outfit.TButton",
            padding=(6, 4),
        )
        style.configure(
            "ActiveOutfit.TButton",
            background=ACCENT_BACKGROUND,
            foreground=ACCENT_FOREGROUND,
            padding=(6, 4),
        )
        style.map(
            "ActiveOutfit.TButton",
            background=[("active", ACCENT)],
        )
        style.configure(
            "Treeview",
            background=TREE_BACKGROUND,
            fieldbackground=TREE_BACKGROUND,
            foreground=TEXT,
            rowheight=27,
            borderwidth=0,
        )
        style.configure(
            "Catalog.Treeview",
            rowheight=self.icon_size + 8,
        )
        for quality_id, colour in QUALITY_COLOURS.items():
            style.configure(
                f"Quality{quality_id}.TCombobox",
                fieldbackground=QUALITY_COMBO_COLOURS[quality_id],
                foreground=colour,
            )
            style.map(
                f"Quality{quality_id}.TCombobox",
                fieldbackground=[("readonly", QUALITY_COMBO_COLOURS[quality_id])],
                foreground=[("readonly", colour)],
            )
        style.configure(
            "Treeview.Heading",
            background=TREE_HEADING_BACKGROUND,
            foreground=TEXT,
            font=(self.ui_font_family, 9, "bold"),
            padding=(6, 8),
        )
        style.map(
            "Treeview",
            background=[("selected", TREE_SELECTED_BACKGROUND)],
            foreground=[("selected", "#ffffff")],
        )

    def _build_interface(self):
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        width = min(2400, max(720, int(screen_width * 0.92)))
        height = min(1500, max(560, int(screen_height * 0.88)))
        width = min(width, max(640, screen_width - 24))
        height = min(height, max(480, screen_height - 48))
        self.root.geometry(f"{width}x{height}")
        self.root.minsize(min(920, width), min(600, height))

        header = ttk.Frame(self.root, padding=(22, 18, 22, 12))
        header.pack(fill="x")
        ttk.Label(header, text="WARDROBE", style="Title.TLabel").pack(
            side="left"
        )

        self.main_notebook = ttk.Notebook(self.root)
        self.main_notebook.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        self.armour_tab = ttk.Frame(self.main_notebook, style="Panel.TFrame")
        self.weapons_tab = ttk.Frame(self.main_notebook, style="Panel.TFrame")
        self.main_notebook.add(
            self.armour_tab,
            text="Armour & Clothing Loadout",
        )
        self.main_notebook.add(self.weapons_tab, text="Weapons & Belt")

        content = ttk.Frame(self.armour_tab, padding=12)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=7, minsize=0)
        content.columnconfigure(1, weight=5, minsize=0)
        content.rowconfigure(0, weight=1)

        self._build_search_panel(content)
        self._build_loadout_panel(content)
        self.weapon_belt_panel = WeaponBeltPanel(
            self.weapons_tab,
            self.weapon_loadout,
            self._on_weapon_belt_changed,
            self.ui_font_family,
        )
        self.weapon_belt_panel.frame.pack(fill="both", expand=True)
        self.root.bind("<Configure>", self._on_root_configure, add="+")

    def _build_menubar(self):
        menu_bar = tk.Menu(self.root)
        settings_menu = tk.Menu(menu_bar, tearoff=False)
        settings_menu.add_command(
            label="Settings...",
            command=self._open_settings_dialog,
        )
        menu_bar.add_cascade(label="Options", menu=settings_menu)
        if self.settings["dev_mode"]:
            developer_menu = tk.Menu(menu_bar, tearoff=False)
            developer_menu.add_command(
                label="Add / edit database items...",
                command=self._open_item_editor,
            )
            developer_menu.add_command(
                label="Review icon item mappings...",
                command=self._open_icon_mapping_review,
            )
            menu_bar.add_cascade(label="Developer", menu=developer_menu)
        self.root.configure(menu=menu_bar)
        self.menu_bar = menu_bar

    def _open_settings_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Wardrobe settings")
        dialog.transient(self.root)
        dialog.resizable(False, False)
        frame = ttk.Frame(dialog, padding=16)
        frame.pack(fill="both", expand=True)

        dev_mode = tk.BooleanVar(value=self.settings["dev_mode"])
        theme = tk.StringVar(value=self.settings["theme"])
        ttk.Checkbutton(
            frame,
            text="Enable developer tools (restart required)",
            variable=dev_mode,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        ttk.Label(frame, text="Colour scheme").grid(
            row=1,
            column=0,
            sticky="w",
            padx=(0, 12),
        )
        ttk.Combobox(
            frame,
            textvariable=theme,
            values=("dark", "steel"),
            state="readonly",
            width=18,
        ).grid(row=1, column=1, sticky="ew")
        ttk.Label(
            frame,
            text="Theme changes take effect after restarting the application.",
            style="Muted.TLabel",
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(12, 12))

        def save():
            settings = {"dev_mode": dev_mode.get(), "theme": theme.get()}
            try:
                save_settings(settings)
            except (OSError, ValueError) as error:
                messagebox.showerror(
                    "Could not save settings",
                    str(error),
                    parent=dialog,
                )
                return
            messagebox.showinfo(
                "Settings saved",
                "Restart the application to apply settings changes.",
                parent=dialog,
            )
            dialog.destroy()

        button_frame = ttk.Frame(frame)
        button_frame.grid(row=3, column=0, columnspan=2, sticky="e")
        ttk.Button(button_frame, text="Cancel", command=dialog.destroy).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(button_frame, text="Save", command=save).pack(side="left")
        dialog.bind("<Escape>", lambda *_: dialog.destroy())
        dialog.grab_set()

    def _open_item_editor(self):
        from Code.developer_ui import ItemEditorWindow

        ItemEditorWindow(self.root, self._refresh_after_database_edit)

    def _open_icon_mapping_review(self):
        from Code.developer_ui import IconMappingReviewWindow

        IconMappingReviewWindow(self.root)

    def _refresh_after_database_edit(self):
        self.variants_by_item, self.lookup_names = load_item_stats()
        self.all_items = search_items(DATABASE_PATH)
        self.all_items_by_id = {
            item["item_id"]: item for item in self.all_items
        }
        for outfit in self.outfits:
            for slot_items in outfit["loadout"].values():
                for layer_id, equipped in list(slot_items.items()):
                    current_item = self.all_items_by_id.get(equipped["item_id"])
                    if current_item is None:
                        del slot_items[layer_id]
                        continue
                    variant = equipped.get("variant")
                    replacement = dict(current_item)
                    if variant is not None:
                        replacement["variant"] = next(
                            (
                                candidate
                                for candidate in self.variants_by_item.get(
                                    equipped["item_id"],
                                    [],
                                )
                                if (
                                    candidate["quality_id"],
                                    candidate["thickness_id"],
                                    candidate["colour_id"],
                                )
                                == (
                                    variant["quality_id"],
                                    variant["thickness_id"],
                                    variant["colour_id"],
                                )
                            ),
                            None,
                        )
                    else:
                        replacement["variant"] = None
                    for key in ("dependent_parent_item_id",):
                        if key in equipped:
                            replacement[key] = equipped[key]
                    slot_items[layer_id] = replacement
        self.refresh_items()
        self._refresh_loadout()

    def _on_root_configure(self, event=None):
        if event is not None and event.widget is not self.root:
            return
        if self.resize_after_id is not None:
            self.root.after_cancel(self.resize_after_id)
        self.resize_after_id = self.root.after(120, self._apply_responsive_scale)

    def _apply_responsive_scale(self):
        self.resize_after_id = None
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        if width <= 1 or height <= 1:
            return
        scale = max(0.65, min(1.25, min(width / 1720, height / 1120)))
        if abs(scale - self.ui_scale) < 0.04:
            return
        self.ui_scale = scale
        self.icon_size = max(40, round(ICON_SIZE * scale))
        self.root.tk.call("tk", "scaling", self.base_tk_scaling * scale)
        ttk.Style(self.root).configure(
            "Catalog.Treeview",
            rowheight=self.icon_size + 8,
        )
        self.icon_images.clear()
        self.placeholder_icon = self._create_placeholder_icon()
        for widgets in self.slot_widgets.values():
            widgets["icon"].configure(
                width=self.icon_size,
                height=self.icon_size,
            )
        self.refresh_items()
        self._refresh_loadout()

    def _build_search_panel(self, parent):
        panel = ttk.Frame(parent, style="Panel.TFrame", padding=16)
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 9))
        panel.columnconfigure(0, weight=1)
        panel.columnconfigure(1, weight=0)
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
        ttk.Button(
            panel,
            text="Show all items",
            command=lambda: self.select_slot(None),
        ).grid(row=2, column=1, sticky="e", pady=(0, 8))

        list_frame = ttk.Frame(panel, style="Panel.TFrame")
        list_frame.grid(row=3, column=0, sticky="nsew")
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.item_tree = ttk.Treeview(
            list_frame,
            columns=(
                "material",
                "quality",
                "thickness",
                "colour",
                "mass",
                "durability",
                "price",
                "stab",
                "slash",
                "bludgeon",
            ),
            style="Catalog.Treeview",
            show="tree headings",
            selectmode="browse",
        )
        self.item_tree.heading(
            "#0",
            text="Item",
            command=lambda: self._sort_item_tree("name"),
        )
        self.item_tree.column("#0", width=245, minwidth=180)
        for column, title, width in (
            ("material", "Material", 100),
            ("quality", "Quality", 95),
            ("thickness", "Thickness", 105),
            ("colour", "Colour", 120),
            ("mass", "kg", 70),
            ("durability", "Durability", 82),
            ("price", "Price", 80),
            ("stab", "Stab", 72),
            ("slash", "Slash", 72),
            ("bludgeon", "Bludgeon", 82),
        ):
            self.item_tree.heading(
                column,
                text=title,
                command=lambda key=column: self._sort_item_tree(key),
            )
            self.item_tree.column(
                column,
                width=width,
                minwidth=58,
                anchor="w"
                if column in ("material", "quality", "thickness", "colour")
                else "e",
            )
        self.item_tree.tag_configure(
            "category",
            background=PANEL,
            foreground=ACCENT,
            font=(self.ui_font_family, 10, "bold"),
        )
        self.item_tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            list_frame, orient="vertical", command=self.item_tree.yview
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.item_tree.configure(yscrollcommand=scrollbar.set)
        horizontal_scrollbar = ttk.Scrollbar(
            list_frame, orient="horizontal", command=self.item_tree.xview
        )
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        self.item_tree.configure(xscrollcommand=horizontal_scrollbar.set)
        self.item_tree.bind("<<TreeviewSelect>>", self._on_item_selected)
        self.item_tree.bind("<<TreeviewOpen>>", self._on_item_tree_open)
        self.item_tree.bind("<Double-1>", self._on_item_double_click)
        self.item_tree.bind("<Return>", self._on_item_double_click)
        self.item_tree.bind("<ButtonPress-1>", self._start_catalog_drag, add="+")
        self.item_tree.bind("<B1-Motion>", self._on_drag_motion, add="+")
        self.item_tree.bind("<ButtonRelease-1>", self._finish_drag, add="+")
        self.item_tree.bind("<Button-3>", self._on_catalog_icon_context_menu, add="+")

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
        for column, weight in enumerate((1, 1, 3, 0)):
            self.variant_frame.columnconfigure(column, weight=weight)
        self.variant_vars = {
            "quality": tk.StringVar(),
            "thickness": tk.StringVar(),
            "colour": tk.StringVar(),
        }
        self.variant_combos = {}
        self.variant_title_labels = {}
        for column, (key, title) in enumerate(
            (("quality", "Quality"), ("thickness", "Thickness"), ("colour", "Colour"))
        ):
            title_label = ttk.Label(
                self.variant_frame, text=title, style="Muted.TLabel"
            )
            title_label.grid(
                row=0,
                column=column,
                columnspan=2 if key == "colour" else 1,
                sticky="w",
                padx=(0, 5),
            )
            self.variant_title_labels[key] = title_label
            combo = ttk.Combobox(
                self.variant_frame,
                textvariable=self.variant_vars[key],
                state="disabled",
                width=12,
            )
            combo.grid(
                row=1,
                column=column,
                sticky="ew",
                padx=(0, 5),
            )
            combo.bind("<<ComboboxSelected>>", self._on_variant_changed)
            self.variant_combos[key] = combo
        self.colour_swatch = tk.Label(
            self.variant_frame,
            width=3,
            relief="solid",
            bd=1,
            bg=ICON_PLACEHOLDER_COLOUR,
        )
        self.colour_swatch.grid(row=1, column=3, sticky="e", padx=(0, 5))
        self.variant_combos["colour"].grid_configure(columnspan=1)

        comparison_frame = ttk.Frame(self.variant_frame, style="Panel.TFrame")
        comparison_frame.grid(
            row=2,
            column=0,
            columnspan=4,
            sticky="ew",
            pady=(8, 0),
        )
        ttk.Label(
            comparison_frame,
            text="CHANGE VS. CURRENT ITEM IN THIS LAYER",
            style="Muted.TLabel",
        ).grid(row=0, column=0, columnspan=6, sticky="w")
        self.comparison_status = ttk.Label(
            comparison_frame,
            text="Select an item to compare its stats.",
            style="Muted.TLabel",
        )
        self.comparison_status.grid(row=2, column=0, columnspan=6, sticky="w")
        self.comparison_labels = {}
        for column, (key, title) in enumerate(
            (
                ("stabDef", "Stab"),
                ("slashDef", "Slash"),
                ("bludgeonDef", "Bludgeon"),
                ("massKg", "Weight"),
                ("durability", "Durability"),
                ("price", "Price"),
            )
        ):
            comparison_frame.columnconfigure(column, weight=1)
            label = tk.Label(
                comparison_frame,
                text=f"{title} -",
                bg=PANEL,
                fg=MUTED_TEXT,
                font=(self.ui_font_family, 8),
                anchor="w",
            )
            label.grid(row=1, column=column, sticky="ew", padx=(0, 4))
            self.comparison_labels[key] = label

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
        panel.rowconfigure(2, weight=2)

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
        ttk.Label(
            toolbar,
            text="Right-click an item icon to edit its image.",
            style="Muted.TLabel",
        ).grid(row=2, column=0, sticky="w", pady=(3, 0))
        ttk.Button(
            toolbar, text="Clear loadout", command=self.clear_loadout
        ).grid(row=0, column=2, rowspan=2, padx=(8, 0))

        outfit_bar = ttk.Frame(panel, style="Panel.TFrame")
        outfit_bar.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self.outfit_buttons = []
        for index in range(OUTFIT_COUNT):
            button = ttk.Button(
                outfit_bar,
                text=f"Outfit {index + 1}",
                style="Outfit.TButton",
                command=lambda outfit_index=index: self._switch_outfit(
                    outfit_index
                ),
            )
            button.pack(side="left", padx=(0, 4))
            self.outfit_buttons.append(button)
        ttk.Button(
            outfit_bar,
            text="Save to file...",
            command=self._save_outfit_file,
        ).pack(side="right", padx=(4, 0))
        ttk.Button(
            outfit_bar,
            text="Load from file...",
            command=self._load_outfit_file,
        ).pack(side="right", padx=(4, 0))

        grid = ttk.Frame(panel, style="Panel.TFrame")
        grid.grid(row=2, column=0, sticky="nsew")
        for column in range(GRID_COLUMNS):
            grid.columnconfigure(column, weight=1, uniform="slot")
        for row in range(GRID_ROWS):
            grid.rowconfigure(row, weight=1, uniform="slot")

        for part in self.body_parts:
            part_name = part["name"].casefold()
            row, column = BODY_SLOT_LAYOUT.get(
                part_name, (GRID_ROWS - 1, (part["sort_order"] - 1) % GRID_COLUMNS)
            )
            slot_frame = tk.Frame(
                grid,
                bg=SLOT_BACKGROUND,
                bd=0,
                highlightthickness=2,
                highlightbackground=ICON_BORDER,
                highlightcolor=ACCENT,
            )
            slot_frame.grid(
                row=row,
                column=column,
                sticky="nsew",
                padx=4,
                pady=4,
            )
            part_title = tk.Label(
                slot_frame,
                text=self._body_part_label(part["id"]).upper(),
                bg=SLOT_BACKGROUND,
                fg=MUTED_TEXT,
                font=(self.ui_font_family, 8, "bold"),
                anchor="w",
                padx=4,
            )
            part_title.pack(fill="x", pady=(3, 0))
            slot_content = tk.Frame(slot_frame, bg=SLOT_BACKGROUND, padx=4, pady=3)
            slot_content.pack(fill="both", expand=True)
            icon_label = tk.Label(
                slot_content,
                image=self.placeholder_icon,
                bg=SLOT_BACKGROUND,
                width=ICON_SIZE,
                height=ICON_SIZE,
            )
            icon_label.pack(side="left", anchor="n", padx=(0, 5))
            info_frame = tk.Frame(slot_content, bg=SLOT_BACKGROUND)
            info_frame.pack(side="left", fill="both", expand=True)
            item_label = tk.Label(
                info_frame,
                text="Empty",
                bg=SLOT_BACKGROUND,
                fg=TEXT,
                font=(self.ui_font_family, 8, "bold"),
                justify="left",
                anchor="w",
                wraplength=105,
            )
            item_label.pack(fill="x")
            quality_label = tk.Label(
                info_frame,
                text="",
                bg=SLOT_BACKGROUND,
                fg=MUTED_TEXT,
                font=(self.ui_font_family, 8, "bold"),
                anchor="w",
            )
            quality_label.pack(fill="x", pady=(2, 0))
            thickness_label = tk.Label(
                info_frame,
                text="",
                bg=SLOT_BACKGROUND,
                fg=TEXT,
                font=(self.ui_font_family, 8),
                anchor="w",
            )
            thickness_label.pack(fill="x")
            colour_row = tk.Frame(info_frame, bg=SLOT_BACKGROUND)
            colour_row.pack(fill="x", pady=(2, 0))
            colour_swatch = tk.Label(
                colour_row,
                width=2,
                relief="solid",
                bd=1,
                bg=ICON_PLACEHOLDER_COLOUR,
            )
            colour_swatch.pack(side="left", padx=(0, 4))
            colour_label = tk.Label(
                colour_row,
                text="",
                bg=SLOT_BACKGROUND,
                fg=TEXT,
                font=(self.ui_font_family, 8),
                anchor="w",
            )
            colour_label.pack(side="left", fill="x", expand=True)

            part_id = part["id"]
            self.slot_buttons[part_id] = slot_frame
            self.slot_widgets[part_id] = {
                "icon": icon_label,
                "item": item_label,
                "quality": quality_label,
                "thickness": thickness_label,
                "colour_swatch": colour_swatch,
                "colour": colour_label,
            }
            self._bind_slot_interactions(slot_frame, part_id)

        stats_panel = ttk.Frame(panel, style="Panel.TFrame")
        stats_panel.grid(row=3, column=0, sticky="ew", pady=(8, 0))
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
        ttk.Label(
            stats_panel,
            text="N/A = stat unavailable; * = total excludes one or more unavailable values",
            style="Muted.TLabel",
        ).grid(row=2, column=0, sticky="w", pady=(3, 0))

        details = ttk.Frame(panel, style="Panel.TFrame", padding=(0, 12, 0, 0))
        details.grid(row=4, column=0, sticky="ew")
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
        self.slot_items.bind("<ButtonPress-1>", self._start_loadout_row_drag, add="+")
        self.slot_items.bind("<B1-Motion>", self._on_drag_motion, add="+")
        self.slot_items.bind("<ButtonRelease-1>", self._finish_drag, add="+")
        self.slot_items.bind(
            "<Button-3>",
            self._on_loadout_icon_context_menu,
            add="+",
        )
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
        self._refresh_outfit_buttons()
        self._refresh_loadout()

    def refresh_items(self):
        query = self.search_var.get().strip().casefold()
        results = []
        for item in self.all_items:
            if (
                self.selected_slot is not None
                and item["anchor_part_id"] != self.selected_slot
            ):
                continue
            if (
                self.selected_slot is not None
                and not self._item_is_available(item)
            ):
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
        self.catalog_sort_values = {}
        self.catalog_variant_items = {}
        grouped_items = {}
        for item in results:
            grouped_items.setdefault(item["category"], []).append(item)
        for category in sorted(grouped_items, key=str.casefold):
            category_items = grouped_items[category]
            category_iid = f"category:{category}"
            self.item_tree.insert(
                "",
                "end",
                iid=category_iid,
                text=f"{category} ({len(category_items)})",
                open=True,
                tags=("category",),
            )
            for item in sorted(
                category_items, key=lambda value: value["display_name"].casefold()
            ):
                variant = self._default_variant_for_item(item)
                self.catalog_sort_values[item["item_id"]] = (
                    self._catalog_sort_values(item, variant)
                )
                self.item_tree.insert(
                    category_iid,
                    "end",
                    iid=str(item["item_id"]),
                    text=item["display_name"],
                    image=self._icon_for_item(
                        item,
                        variant["colour_id"] if variant is not None else None,
                        variant.get("item_uid") if variant is not None else None,
                    ),
                    values=self._catalog_display_values(item, variant),
                )
                if self.variants_by_item.get(item["item_id"]):
                    self.item_tree.insert(
                        str(item["item_id"]),
                        "end",
                        iid=f"variant-placeholder:{item['item_id']}",
                        text="Expand to inspect variants",
                        values=("",) * 10,
                    )
        if self.catalog_sort_column is not None:
            self._sort_item_tree(
                self.catalog_sort_column,
                self.catalog_sort_reverse,
            )
        self._refresh_icon_status(len(results))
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
        selected_iid = selection[0]
        selected_variant = None
        if selected_iid in self.catalog_variant_items:
            self.selected_item_id, selected_variant = self.catalog_variant_items[
                selected_iid
            ]
        elif selected_iid.isdigit():
            self.selected_item_id = int(selected_iid)
        else:
            self.selected_item_id = None
            self.selected_item = None
            self.selected_source = None
            self.selected_equipped_item = None
            self._set_variant_controls(None)
            self._build_dependent_selectors(None)
            self._show_item_details(None)
            self._update_add_button()
            return
        item = self.items[self.selected_item_id]
        self.selected_item = item
        self.selected_source = "catalog"
        self.selected_equipped_item = None
        self._set_variant_controls(item, selected_variant)
        self._build_dependent_selectors(item)
        self._show_item_details(item)
        self._update_add_button()

    def _on_item_tree_open(self, *_):
        item_id_text = self.item_tree.focus()
        if not item_id_text.isdigit():
            return
        item_id = int(item_id_text)
        placeholder_id = f"variant-placeholder:{item_id}"
        if not self.item_tree.exists(placeholder_id):
            return
        self.item_tree.delete(placeholder_id)
        item = self.items.get(item_id)
        if item is None:
            return
        variants_by_colour = {}
        for variant in self.variants_by_item.get(item_id, []):
            variants_by_colour.setdefault(variant["colour_id"], []).append(variant)
        default_variant = self._default_variant_for_item(item)
        for colour_id, colour_variants in sorted(variants_by_colour.items()):
            variant = next(
                (
                    candidate
                    for candidate in colour_variants
                    if default_variant is not None
                    and candidate["quality_id"] == default_variant["quality_id"]
                    and candidate["thickness_id"] == default_variant["thickness_id"]
                ),
                next(
                    (
                        candidate
                        for candidate in colour_variants
                        if candidate["quality_id"] == 4
                    ),
                    colour_variants[0],
                ),
            )
            variant_iid = f"variant:{item_id}:{colour_id}"
            self.catalog_variant_items[variant_iid] = (item_id, variant)
            display_values = list(self._catalog_display_values(item, variant))
            display_values[1] = ""
            display_values[2] = ""
            self.item_tree.insert(
                str(item_id),
                "end",
                iid=variant_iid,
                text=self.lookup_names["colour"][colour_id],
                image=self._icon_for_item(
                    item,
                    colour_id,
                    variant.get("item_uid"),
                ),
                values=display_values,
                tags=(self._catalog_colour_tag(colour_id),),
            )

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

    def _catalog_sort_values(self, item, variant):
        return {
            "name": item["display_name"].casefold(),
            "material": item["material"].casefold(),
            "quality": (
                self.lookup_names["quality"][variant["quality_id"]].casefold()
                if variant is not None
                else None
            ),
            "mass": self._sortable_stat(variant, "massKg"),
            "durability": self._sortable_stat(variant, "durability"),
            "price": self._sortable_stat(variant, "price"),
            "stab": self._sortable_stat(variant, "stabDef"),
            "slash": self._sortable_stat(variant, "slashDef"),
            "bludgeon": self._sortable_stat(variant, "bludgeonDef"),
        }

    def _sortable_stat(self, variant, column):
        if variant is None or not math.isfinite(variant[column]):
            return None
        return variant[column]

    def _format_stat(self, value, precision):
        if not math.isfinite(value):
            return "N/A"
        return f"{value:.{precision}f}"

    def _catalog_display_values(self, item, variant):
        if variant is None:
            return (
                item["material"],
                "N/A",
                "N/A",
                "N/A",
                "N/A",
                "N/A",
                "N/A",
                "N/A",
                "N/A",
                "N/A",
            )
        return (
            item["material"],
            self.lookup_names["quality"][variant["quality_id"]],
            self.lookup_names["thickness"][variant["thickness_id"]],
            self.lookup_names["colour"][variant["colour_id"]],
            self._format_stat(variant["massKg"], 2),
            self._format_stat(variant["durability"], 1),
            self._format_stat(variant["price"], 1),
            self._format_stat(variant["stabDef"], 1),
            self._format_stat(variant["slashDef"], 1),
            self._format_stat(variant["bludgeonDef"], 1),
        )

    def _colour_hex(self, colour_id):
        colour_name = self.lookup_names["colour"][colour_id]
        if colour_name.casefold() in COLOUR_SWATCHES:
            return COLOUR_SWATCHES[colour_name.casefold()]
        try:
            rgb = ImageColor.getrgb(colour_name)
            return "#{:02x}{:02x}{:02x}".format(*rgb[:3])
        except ValueError:
            return "#777777"

    def _catalog_colour_tag(self, colour_id):
        colour = self._colour_hex(colour_id)
        red, green, blue = ImageColor.getrgb(colour)
        brightness = (red * 299 + green * 587 + blue * 114) / 1000
        foreground = BACKGROUND if brightness > 145 else TEXT
        tag = f"variant-colour-{colour_id}"
        self.item_tree.tag_configure(
            tag,
            background=colour,
            foreground=foreground,
        )
        return tag

    def _refresh_variant_visuals(self):
        variant = self.selected_variant
        if variant is None:
            self.variant_title_labels["quality"].configure(foreground=MUTED_TEXT)
            self.variant_combos["quality"].configure(style="TCombobox")
            self.colour_swatch.configure(bg=ICON_PLACEHOLDER_COLOUR)
            self._refresh_stat_comparison()
            return
        self.variant_title_labels["quality"].configure(
            foreground=QUALITY_COLOURS.get(
                variant["quality_id"],
                MUTED_TEXT,
            )
        )
        self.variant_combos["quality"].configure(
            style=f"Quality{variant['quality_id']}.TCombobox"
        )
        self.colour_swatch.configure(
            bg=self._colour_hex(variant["colour_id"]),
        )
        self._refresh_stat_comparison()

    def _refresh_stat_comparison(self):
        if self.selected_item is None or self.selected_variant is None:
            self.comparison_status.configure(
                text="Select an item to compare its stats."
            )
            for key, title in (
                ("stabDef", "Stab"),
                ("slashDef", "Slash"),
                ("bludgeonDef", "Bludgeon"),
                ("massKg", "Weight"),
                ("durability", "Durability"),
                ("price", "Price"),
            ):
                self.comparison_labels[key].configure(
                    text=f"{title} -",
                    fg=MUTED_TEXT,
                )
            return

        item = self.selected_item
        baseline_item = self.loadout.get(item["anchor_part_id"], {}).get(
            item["layer_id"]
        )
        baseline = baseline_item.get("variant") if baseline_item else None
        if baseline is None:
            self.comparison_status.configure(
                text="No item currently equipped in this layer."
            )
        else:
            self.comparison_status.configure(
                text=f"Compared with {baseline_item['display_name']}."
            )

        labels = {
            "stabDef": "Stab",
            "slashDef": "Slash",
            "bludgeonDef": "Bludgeon",
            "massKg": "Weight",
            "durability": "Durability",
            "price": "Price",
        }
        for key, label in self.comparison_labels.items():
            candidate_value = self.selected_variant[key]
            baseline_value = baseline[key] if baseline is not None else None
            if not math.isfinite(candidate_value):
                text, colour = f"{labels[key]} -", MUTED_TEXT
            elif baseline_value is None:
                text, colour = f"{labels[key]} 0.0", TEXT
            elif not math.isfinite(baseline_value):
                text, colour = f"{labels[key]} -", MUTED_TEXT
            else:
                difference = candidate_value - baseline_value
                precision = 2 if key == "massKg" else 1
                candidate_text = f"{candidate_value:.{precision}f}"
                if math.isclose(difference, 0.0, abs_tol=0.05):
                    text, colour = f"{labels[key]} {candidate_text} =", TEXT
                elif difference > 0:
                    text, colour = (
                        f"{labels[key]} {candidate_text} ({difference:+.1f})",
                        "#78c98b",
                    )
                else:
                    text, colour = (
                        f"{labels[key]} {candidate_text} ({difference:+.1f})",
                        "#e9877f",
                    )
            label.configure(text=text, fg=colour)

    def _icon_for_item(self, item, colour_id, item_uid=None):
        cache_key = (item["item_id"], colour_id)
        if cache_key in self.icon_images:
            return self.icon_images[cache_key]

        try:
            icon_path = self._find_icon_path(
                item["item_id"],
                colour_id,
                item,
                item_uid,
            )
        except (OSError, ValueError) as error:
            self.icon_errors[ICON_DIRECTORY / "icon_overrides.json"] = str(error)
            return self.placeholder_icon
        if icon_path is None or not icon_path.is_file():
            return self.placeholder_icon
        try:
            with Image.open(icon_path) as source:
                image = ImageOps.fit(
                    source.convert("RGBA"),
                    (self.icon_size, self.icon_size),
                    method=Image.Resampling.LANCZOS,
                )
        except (OSError, ValueError) as error:
            self.icon_errors[icon_path] = str(error)
            return self.placeholder_icon

        photo = ImageTk.PhotoImage(image, master=self.root)
        self.icon_images[cache_key] = photo
        return photo

    def _find_icon_path(self, item_id, colour_id, item=None, item_uid=None):
        custom_path = self._custom_icon_path(item_id, colour_id)
        if custom_path is not None:
            return custom_path
        if item is not None:
            for part in item.get("coverage_parts", []):
                icon_path = (
                    ICON_DIRECTORY
                    / "by_id"
                    / str(part["id"])
                    / str(item_id)
                    / f"{item_id}-{colour_id if colour_id is not None else 'default'}.webp"
                )
                if icon_path.is_file():
                    return icon_path
        if colour_id is not None:
            filename = f"{item_id}-{colour_id}.webp"
            direct_path = ICON_DIRECTORY / filename
            if direct_path.is_file():
                return direct_path
        if self.icon_paths_by_name is None:
            paths_by_name = {}
            for path in sorted(ICON_DIRECTORY.rglob("*")):
                if path.is_file() and path.suffix.casefold() == ".webp":
                    paths_by_name.setdefault(path.name.casefold(), path)
            self.icon_paths_by_name = paths_by_name
        if colour_id is not None:
            indexed_path = self.icon_paths_by_name.get(filename.casefold())
            if indexed_path is not None:
                return indexed_path
        if item is not None:
            return self._find_asset_icon_path(item, item_uid)
        return None

    def _find_asset_icon_path(self, item, item_uid=None):
        if self.icon_asset_paths_by_item is None:
            paths_by_item = {}
            for path in sorted(ICON_DIRECTORY.rglob("*.webp")):
                if path.parent.parent.parent == ICON_DIRECTORY:
                    paths_by_item.setdefault(path.parent.name, []).append(path)
            self.icon_asset_paths_by_item = paths_by_item

        identity = " ".join(
            str(item.get(key, ""))
            for key in (
                "item_name",
                "display_name",
                "style",
                "tier",
                "category",
                "material",
            )
        )
        identity_tokens = self._icon_name_tokens(identity)
        if item_uid:
            identity_tokens.update(self._icon_name_tokens(item_uid))
        if not identity_tokens:
            return None

        preferred_parts = self._icon_folders_for_item(item)
        if not preferred_parts:
            return None
        mapped_icon_ids = self._mapped_icon_ids(identity_tokens)
        if mapped_icon_ids:
            mapped_matches = []
            for icon_id in mapped_icon_ids:
                paths = self.icon_asset_paths_by_item.get(icon_id)
                if not paths:
                    continue
                part_folder = paths[0].parent.parent.name.casefold()
                if part_folder in preferred_parts:
                    mapped_matches.append((part_folder, icon_id, paths[0]))
            if mapped_matches:
                return min(
                    mapped_matches,
                    key=lambda result: (
                        result[0],
                        result[1].casefold(),
                        result[2].name.casefold(),
                    ),
                )[2]

        matches = []
        for item_folder, paths in self.icon_asset_paths_by_item.items():
            folder_tokens = self._icon_name_tokens(item_folder)
            if folder_tokens and folder_tokens.issubset(identity_tokens):
                part_folder = paths[0].parent.parent.name.casefold()
                if part_folder in preferred_parts:
                    matches.append((len(folder_tokens), item_folder, paths[0]))
        if not matches:
            return None
        best_token_count = max(result[0] for result in matches)
        best_matches = [
            result for result in matches if result[0] == best_token_count
        ]
        return min(best_matches, key=lambda result: result[1].casefold())[2]

    def _mapped_icon_ids(self, identity_tokens):
        if self.icon_name_mapping is None:
            mapping_file = ICON_DIRECTORY / "icon_name_map.json"
            source_mapping_file = ICON_DIRECTORY / "iconid.csv"
            if mapping_file.is_file():
                with mapping_file.open("r", encoding="utf-8") as map_file:
                    data = json.load(map_file)
                if (
                    not isinstance(data, dict)
                    or data.get("version") != MAPPING_VERSION
                    or not isinstance(data.get("items"), dict)
                ):
                    raise ValueError(f"Invalid icon name map: {mapping_file}")
                self.icon_name_mapping = data["items"]
            elif source_mapping_file.is_file():
                self.icon_name_mapping = load_icon_name_mappings(
                    source_mapping_file
                )
            else:
                self.icon_name_mapping = {}

        candidates = []
        for normalized_name, mapping in self.icon_name_mapping.items():
            name_tokens = self._icon_name_tokens(mapping["name"])
            if name_tokens and name_tokens.issubset(identity_tokens):
                candidates.append(
                    (
                        len(name_tokens),
                        normalized_name,
                        mapping["icon_ids"],
                    )
                )
        if not candidates:
            return ()
        best_length = max(candidate[0] for candidate in candidates)
        return tuple(
            sorted(
                {
                    icon_id
                    for length, _, icon_ids in candidates
                    if length == best_length
                    for icon_id in icon_ids
                },
                key=str.casefold,
            )
        )

    def _icon_folders_for_item(self, item):
        coverage_parts = item.get("coverage_parts", [])
        if not coverage_parts:
            return set()
        folder_names = {
            path.name.casefold()
            for path in ICON_DIRECTORY.iterdir()
            if path.is_dir()
        }
        aliases = {
            "torso": "body",
            "arm": "arms",
            "leg": "legs",
            "foot": "feet",
            "hand": "hands",
            "shoulder": "shoulders",
            "elbow": "elbows",
            "forearm": "forearms",
            "knee": "knees",
            "thigh": "thighs",
        }
        folders = set()
        for part in coverage_parts:
            part_name = part["name"].casefold()
            expected = aliases.get(part_name, part_name)
            if expected in folder_names:
                folders.add(expected)
        return folders

    @staticmethod
    def _icon_name_tokens(value):
        return {
            token.casefold()
            for token in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?=[A-Z]|$)", value)
            if len(token) > 1
        }

    def _create_placeholder_icon(self):
        image = Image.new(
            "RGBA",
            (self.icon_size, self.icon_size),
            ICON_PLACEHOLDER_COLOUR,
        )
        ImageDraw.Draw(image).rectangle(
            (0, 0, self.icon_size - 1, self.icon_size - 1),
            outline=ICON_BORDER,
            width=2,
        )
        return ImageTk.PhotoImage(image, master=self.root)

    def _refresh_icon_status(self, result_count):
        count_text = (
            f"{result_count} item{'s' if result_count != 1 else ''} found"
        )
        if self.icon_errors:
            first_path = next(iter(self.icon_errors))
            count_text += (
                f" · {len(self.icon_errors)} icon issue(s) "
                f"(first: {first_path.name})"
            )
        self.result_count.configure(text=count_text)

    def _update_catalog_item_image(self, item, variant):
        if item is None or self.selected_source != "catalog":
            return
        item_id = item["item_id"]
        if not self.item_tree.exists(str(item_id)):
            return
        colour_id = variant["colour_id"] if variant is not None else None
        self.catalog_sort_values[item_id] = self._catalog_sort_values(item, variant)
        icon = self._icon_for_item(
            item,
            colour_id,
            variant.get("item_uid") if variant is not None else None,
        )
        self.item_tree.item(
            str(item_id),
            image=icon,
            values=self._catalog_display_values(item, variant),
        )
        selected = self.item_tree.selection()
        if (
            variant is not None
            and selected
            and selected[0] in self.catalog_variant_items
            and self.catalog_variant_items[selected[0]][0] == item_id
        ):
            self.catalog_variant_items[selected[0]] = (item_id, variant)
            display_values = list(self._catalog_display_values(item, variant))
            display_values[1] = ""
            display_values[2] = ""
            self.item_tree.item(
                selected[0],
                image=icon,
                values=display_values,
            )
        self._refresh_icon_status(len(self.items))
        if self.catalog_sort_column is not None:
            self._sort_item_tree(
                self.catalog_sort_column,
                self.catalog_sort_reverse,
            )

    def _sort_item_tree(self, column, reverse=None):
        if reverse is None:
            if self.catalog_sort_column == column:
                self.catalog_sort_reverse = not self.catalog_sort_reverse
            else:
                self.catalog_sort_column = column
                self.catalog_sort_reverse = False
        else:
            self.catalog_sort_column = column
            self.catalog_sort_reverse = reverse

        for category_iid in self.item_tree.get_children(""):
            item_ids = list(self.item_tree.get_children(category_iid))
            sortable = [
                (self.catalog_sort_values[int(item_id)][column], item_id)
                for item_id in item_ids
            ]
            populated = [(value, item_id) for value, item_id in sortable if value is not None]
            missing = [item_id for value, item_id in sortable if value is None]
            populated.sort(
                key=lambda entry: entry[0],
                reverse=self.catalog_sort_reverse,
            )
            ordered_ids = [item_id for _, item_id in populated] + missing
            for index, item_id in enumerate(ordered_ids):
                self.item_tree.move(item_id, category_iid, index)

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
            self._refresh_variant_visuals()
            return

        variants = self.variants_by_item.get(item["item_id"], [])
        if not variants:
            for key, combo in self.variant_combos.items():
                self.variant_vars[key].set("")
                combo.configure(values=(), state="disabled")
            self._refresh_variant_visuals()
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
                self._refresh_variant_visuals()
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
        self._update_catalog_item_image(self.selected_item, self.selected_variant)
        self._show_item_details(self.selected_item)
        self._update_add_button()
        self._refresh_variant_visuals()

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
                    f"Price: {self._format_stat(variant['price'], 1)} Gr  |  "
                    f"Durability: {self._format_stat(variant['durability'], 1)}  |  "
                    f"Weight: {self._format_stat(variant['massKg'], 2)} kg",
                    f"Defence: {self._format_stat(variant['stabDef'], 1)} stab / "
                    f"{self._format_stat(variant['slashDef'], 1)} slash / "
                    f"{self._format_stat(variant['bludgeonDef'], 1)} bludgeon",
                )
            )
        else:
            details.append("No matching stats variant is available.")
        self.item_details.configure(text="\n".join(details))

    def select_slot(self, slot_index, toggle=False):
        if toggle and slot_index == self.selected_slot:
            slot_index = None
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
        self.outfits[self.active_outfit]["loadout"] = self.loadout
        self._refresh_loadout()
        self.refresh_items()

    def _active_outfit_name(self):
        return self.outfits[self.active_outfit]["name"]

    def _refresh_outfit_buttons(self):
        for index, button in enumerate(self.outfit_buttons):
            outfit = self.outfits[index]
            button.configure(
                text=outfit["name"],
                style=(
                    "ActiveOutfit.TButton"
                    if index == self.active_outfit
                    else "Outfit.TButton"
                ),
            )

    def _store_active_outfit(self):
        self.outfits[self.active_outfit]["loadout"] = self.loadout
        self.outfits[self.active_outfit]["weapons"] = self.weapon_loadout

    def _switch_outfit(self, outfit_index):
        if outfit_index == self.active_outfit:
            return
        self._store_active_outfit()
        self.active_outfit = outfit_index
        outfit = self.outfits[outfit_index]
        self.loadout = outfit["loadout"]
        self.weapon_loadout = outfit["weapons"]
        self.weapon_belt_panel.set_equipment(self.weapon_loadout)
        self.selected_item_id = None
        self.selected_item = None
        self.selected_source = None
        self.selected_equipped_item = None
        self.selected_variant = None
        self._refresh_outfit_buttons()
        self._refresh_loadout()
        self.refresh_items()

    def _on_weapon_belt_changed(self, equipment):
        self.weapon_loadout = validate_weapon_belt_loadout(equipment)
        self.outfits[self.active_outfit]["weapons"] = self.weapon_loadout

    def _serialize_active_outfit(self):
        self._store_active_outfit()
        armour = []
        for item in self._equipped_items():
            variant = item.get("variant")
            if variant is None:
                raise ValueError(
                    f"{item['display_name']} has no variant and cannot be saved."
                )
            armour.append(
                {
                    "item_id": item["item_id"],
                    "quality_id": variant["quality_id"],
                    "thickness_id": variant["thickness_id"],
                    "colour_id": variant["colour_id"],
                    "dependent_parent_item_id": item.get(
                        "dependent_parent_item_id"
                    ),
                }
            )
        return {
            "version": OUTFIT_FILE_VERSION,
            "name": self._active_outfit_name(),
            "armour": sorted(armour, key=lambda entry: entry["item_id"]),
            "weapon_belt": dict(self.weapon_loadout),
        }

    def _deserialize_outfit(self, data):
        if not isinstance(data, dict):
            raise ValueError("The outfit file must contain a JSON object.")
        if data.get("version") != OUTFIT_FILE_VERSION:
            raise ValueError(
                f"Unsupported outfit file version: {data.get('version')!r}"
            )
        name = data.get("name", "Imported outfit")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("The outfit name must be a non-empty string.")
        saved_items = data.get("armour")
        if not isinstance(saved_items, list):
            raise ValueError("The outfit file must contain an armour list.")

        loadout = {part["id"]: {} for part in self.body_parts}
        equipped_by_id = {}
        for saved_item in saved_items:
            if not isinstance(saved_item, dict):
                raise ValueError("Each saved armour item must be an object.")
            item_id = saved_item.get("item_id")
            if type(item_id) is not int:
                raise ValueError("An armour item has an invalid item ID.")
            item = self.all_items_by_id.get(item_id)
            if item is None:
                raise ValueError(f"Unknown armour item ID: {item_id}")
            slot_id = item["anchor_part_id"]
            if slot_id not in loadout:
                raise ValueError(f"{item['display_name']} has no valid body slot.")
            variant_ids = tuple(
                saved_item.get(key)
                for key in ("quality_id", "thickness_id", "colour_id")
            )
            if any(type(value) is not int for value in variant_ids):
                raise ValueError(
                    f"{item['display_name']} has invalid variant IDs."
                )
            variant = next(
                (
                    candidate
                    for candidate in self.variants_by_item.get(item_id, [])
                    if (
                        candidate["quality_id"],
                        candidate["thickness_id"],
                        candidate["colour_id"],
                    )
                    == variant_ids
                ),
                None,
            )
            if variant is None:
                raise ValueError(
                    f"{item['display_name']} has a variant not present in the database."
                )
            if item["layer_id"] in loadout[slot_id]:
                raise ValueError(
                    f"More than one item is saved in {item['layer']} for "
                    f"{self._body_part_label(slot_id)}."
                )
            equipped_item = dict(item)
            equipped_item["variant"] = variant
            parent_id = saved_item.get("dependent_parent_item_id")
            if parent_id is not None:
                if type(parent_id) is not int:
                    raise ValueError(
                        f"{item['display_name']} has an invalid dependent parent ID."
                    )
                equipped_item["dependent_parent_item_id"] = parent_id
            loadout[slot_id][item["layer_id"]] = equipped_item
            equipped_by_id[item_id] = equipped_item

        for item in equipped_by_id.values():
            parent_id = item.get("dependent_parent_item_id")
            if parent_id is None:
                continue
            parent = equipped_by_id.get(parent_id)
            expected_parent = DEPENDENT_PARENT_BY_CATEGORY.get(item["category"])
            if parent is None or parent["category"] != expected_parent:
                raise ValueError(
                    f"{item['display_name']} is saved without its required parent."
                )

        weapons = validate_weapon_belt_loadout(data.get("weapon_belt", {}))
        return name.strip(), loadout, weapons

    def _save_outfit_file(self):
        suggested_name = re.sub(
            r"[^A-Za-z0-9._ -]+",
            "_",
            self._active_outfit_name(),
        ).strip(" .")
        filename = filedialog.asksaveasfilename(
            parent=self.root,
            title="Save outfit",
            defaultextension=".json",
            filetypes=(("Wardrobe outfit", "*.json"), ("All files", "*.*")),
            initialfile=f"{suggested_name or 'Outfit'}.json",
        )
        if not filename:
            return
        try:
            data = self._serialize_active_outfit()
            with Path(filename).open("w", encoding="utf-8") as outfit_file:
                json.dump(data, outfit_file, ensure_ascii=False, indent=2)
        except (OSError, ValueError) as error:
            messagebox.showerror("Could not save outfit", str(error), parent=self.root)
            return
        messagebox.showinfo(
            "Outfit saved",
            f"Saved {self._active_outfit_name()} to {filename}.",
            parent=self.root,
        )

    def _load_outfit_file(self):
        filename = filedialog.askopenfilename(
            parent=self.root,
            title="Load outfit",
            filetypes=(("Wardrobe outfit", "*.json"), ("All files", "*.*")),
        )
        if not filename:
            return
        try:
            with Path(filename).open("r", encoding="utf-8") as outfit_file:
                data = json.load(outfit_file)
            name, loadout, weapons = self._deserialize_outfit(data)
        except (OSError, ValueError) as error:
            messagebox.showerror("Could not load outfit", str(error), parent=self.root)
            return
        self.outfits[self.active_outfit] = {
            "name": name,
            "loadout": loadout,
            "weapons": weapons,
        }
        self.loadout = loadout
        self.weapon_loadout = weapons
        self.weapon_belt_panel.set_equipment(weapons)
        self._refresh_outfit_buttons()
        self._refresh_loadout()
        self.refresh_items()

    def _refresh_loadout(self):
        if self.slot_hover_window is not None:
            self._cancel_slot_hover_close()
            self._close_slot_hover()
        for part in self.body_parts:
            part_id = part["id"]
            slot_frame = self.slot_buttons[part_id]
            widgets = self.slot_widgets[part_id]
            local_items = sorted(
                self.loadout[part_id].values(), key=lambda item: item["layer_id"]
            )
            covering_items = self._items_covering(part_id)
            top_item = self._top_item_for_part(part_id)
            if top_item is None:
                photo = self.placeholder_icon
                widgets["item"].configure(text="Empty")
                widgets["quality"].configure(text="", fg=MUTED_TEXT)
                widgets["thickness"].configure(text="")
                widgets["colour_swatch"].configure(bg=ICON_PLACEHOLDER_COLOUR)
                widgets["colour"].configure(text="No variant")
            else:
                variant = top_item.get("variant")
                if variant is None:
                    widgets["quality"].configure(text="No stats", fg=MUTED_TEXT)
                    widgets["thickness"].configure(text="")
                    widgets["colour_swatch"].configure(
                        bg=ICON_PLACEHOLDER_COLOUR
                    )
                    widgets["colour"].configure(text="No colour")
                else:
                    quality_id = variant["quality_id"]
                    widgets["quality"].configure(
                        text=self.lookup_names["quality"][quality_id],
                        fg=QUALITY_COLOURS.get(quality_id, MUTED_TEXT),
                    )
                    widgets["thickness"].configure(
                        text=self.lookup_names["thickness"][variant["thickness_id"]]
                    )
                    colour_id = variant["colour_id"]
                    widgets["colour_swatch"].configure(
                        bg=self._colour_hex(colour_id)
                    )
                    widgets["colour"].configure(
                        text=self.lookup_names["colour"][colour_id]
                    )
                colour_id = variant["colour_id"] if variant is not None else None
                photo = self._icon_for_item(
                    top_item,
                    colour_id,
                    variant.get("item_uid") if variant is not None else None,
                )
                widgets["item"].configure(text=top_item["display_name"])
            self.slot_icon_refs[part_id] = photo
            widgets["icon"].configure(image=photo)
            slot_frame.configure(
                bg=SLOT_ACTIVE_BACKGROUND
                if local_items
                else SLOT_COVERED_BACKGROUND
                if covering_items
                else SLOT_BACKGROUND,
                highlightbackground=ACCENT
                if part_id == self.selected_slot
                else SLOT_IDLE_BACKGROUND,
            )
        for row in self.slot_items.get_children():
            self.slot_items.delete(row)
        if self.selected_slot is None:
            self.slot_status.configure(
                text=f"All items visible · {self._active_outfit_name()}"
            )
            self.coverage_details.configure(
                text="Click a body slot to filter the catalogue, or use Show all items."
            )
            self._refresh_defense_stats()
            self._refresh_stat_comparison()
            return
        part_name = self._body_part_label(self.selected_slot)
        local_items = self.loadout[self.selected_slot]
        covering_items = self._items_for_part(self.selected_slot)
        self.slot_status.configure(
            text=(
                f"{part_name} selected - {len(covering_items)} equipped "
                f"layer{'s' if len(covering_items) != 1 else ''} cover this slot · "
                f"{self._active_outfit_name()}"
            )
        )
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
        self._refresh_stat_comparison()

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
            part["id"]: {
                column: {"total": 0.0, "available": 0, "missing": 0}
                for column in ("stabDef", "slashDef", "bludgeonDef")
            }
            for part in self.body_parts
        }
        for item in self._equipped_items():
            variant = item.get("variant")
            if variant is None:
                continue
            for part in item["coverage_parts"]:
                part_totals = totals.get(part["id"])
                if part_totals is None:
                    continue
                for column in ("stabDef", "slashDef", "bludgeonDef"):
                    stat = part_totals[column]
                    if math.isfinite(variant[column]):
                        stat["total"] += variant[column]
                        stat["available"] += 1
                    else:
                        stat["missing"] += 1

        for row in self.defense_tree.get_children():
            self.defense_tree.delete(row)
        for part in self.body_parts:
            stats = totals[part["id"]]
            displayed_stats = []
            for column in ("stabDef", "slashDef", "bludgeonDef"):
                stat = stats[column]
                if stat["available"]:
                    value = f"{stat['total']:.1f}"
                    if stat["missing"]:
                        value += "*"
                elif stat["missing"]:
                    value = "N/A"
                else:
                    value = "0.0"
                displayed_stats.append(value)
            self.defense_tree.insert(
                "",
                "end",
                iid=str(part["id"]),
                values=(
                    self._body_part_label(part["id"]),
                    *displayed_stats,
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

    def _items_for_part(self, part_id):
        by_item_id = {
            item["item_id"]: item
            for item in self.loadout.get(part_id, {}).values()
        }
        by_item_id.update(
            {
                item["item_id"]: item
                for item in self._items_covering(part_id)
            }
        )
        return sorted(
            by_item_id.values(),
            key=lambda item: (item["layer_id"], item["item_id"]),
            reverse=True,
        )

    def _top_item_for_part(self, part_id):
        items = self._items_for_part(part_id)
        return items[0] if items else None

    def _cancel_slot_hover_close(self, *_):
        if self.slot_hover_after_id is not None:
            self.root.after_cancel(self.slot_hover_after_id)
            self.slot_hover_after_id = None

    def _schedule_slot_hover_close(self, *_):
        self._cancel_slot_hover_close()
        self.slot_hover_after_id = self.root.after(
            250,
            self._close_slot_hover,
        )

    def _close_slot_hover(self):
        self.slot_hover_after_id = None
        if self.slot_hover_window is not None:
            self.slot_hover_window.destroy()
        self.slot_hover_window = None
        self.slot_hover_part_id = None

    def _bind_slot_hover_events(self, widget):
        widget.bind("<Enter>", self._cancel_slot_hover_close, add="+")
        widget.bind("<Leave>", self._schedule_slot_hover_close, add="+")
        for child in widget.winfo_children():
            self._bind_slot_hover_events(child)

    def _bind_slot_interactions(self, widget, part_id):
        widget.bind(
            "<Enter>",
            lambda event, slot_id=part_id: self._show_slot_hover(slot_id, event),
        )
        widget.bind("<Leave>", self._schedule_slot_hover_close)
        widget.bind(
            "<ButtonPress-1>",
            lambda event, slot_id=part_id: self._start_slot_drag(slot_id, event),
        )
        widget.bind("<B1-Motion>", self._on_drag_motion)
        widget.bind("<ButtonRelease-1>", self._finish_drag)
        widget.bind(
            "<Button-3>",
            lambda event, slot_id=part_id: self._on_slot_icon_context_menu(
                slot_id,
                event,
            ),
        )
        for child in widget.winfo_children():
            self._bind_slot_interactions(child, part_id)

    def _on_catalog_icon_context_menu(self, event):
        row_id = self.item_tree.identify_row(event.y)
        if row_id in self.catalog_variant_items:
            item_id, variant = self.catalog_variant_items[row_id]
        elif row_id.isdigit():
            item_id = int(row_id)
            item = self.all_items_by_id.get(item_id)
            variant = (
                self.selected_variant
                if self.selected_item_id == item_id
                else self._default_variant_for_item(item)
            ) if item is not None else None
        else:
            return "break"

        item = self.all_items_by_id.get(item_id)
        if item is not None:
            self._open_icon_editor(item, variant)
        return "break"

    def _on_slot_icon_context_menu(self, part_id, _):
        item = self._top_item_for_part(part_id)
        if item is not None:
            self._open_icon_editor(item, item.get("variant"))
        return "break"

    def _on_loadout_icon_context_menu(self, event):
        row_id = self.slot_items.identify_row(event.y)
        if not row_id.isdigit() or self.selected_slot is None:
            return "break"
        item_id = int(row_id)
        item = next(
            (
                equipped
                for equipped in self.loadout[self.selected_slot].values()
                if equipped["item_id"] == item_id
            ),
            None,
        )
        if item is not None:
            self._open_icon_editor(item, item.get("variant"))
        return "break"

    def _open_icon_editor(self, item, variant):
        colour_id = variant.get("colour_id") if variant is not None else None
        popup = tk.Toplevel(self.root)
        popup.title("Edit item icon")
        popup.transient(self.root)
        popup.resizable(False, False)
        frame = ttk.Frame(popup, padding=14)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        ttk.Label(
            frame,
            text=f"{item['display_name']} - "
            + (
                self.lookup_names["colour"][colour_id]
                if colour_id is not None
                else "all colours"
            ),
            style="Panel.TLabel",
            wraplength=300,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        preview = ttk.Label(frame)
        preview.grid(row=1, column=0, columnspan=2, pady=(0, 10))
        use_override = tk.BooleanVar(value=False)

        def update_preview():
            photo = self._icon_for_item(
                item,
                colour_id,
                variant.get("item_uid") if variant is not None else None,
            )
            preview.configure(image=photo)
            preview.image = photo

        def choose_icon():
            filename = filedialog.askopenfilename(
                parent=popup,
                title="Choose an icon image",
                filetypes=(
                    ("Image files", "*.webp *.png *.jpg *.jpeg *.bmp *.gif"),
                    ("All files", "*.*"),
                ),
            )
            if not filename:
                return
            try:
                self._save_item_icon(
                    item,
                    colour_id,
                    Path(filename),
                    use_override.get(),
                )
            except (OSError, ValueError) as error:
                messagebox.showerror(
                    "Could not save icon",
                    str(error),
                    parent=popup,
                )
                return
            self._refresh_icons_after_edit()
            update_preview()

        def reset_icon():
            try:
                if use_override.get():
                    self._remove_custom_icon(item["item_id"], colour_id)
                else:
                    self._remove_database_icon(item, colour_id)
            except (OSError, ValueError) as error:
                messagebox.showerror(
                    "Could not reset icon",
                    str(error),
                    parent=popup,
                )
                return
            self._refresh_icons_after_edit()
            update_preview()

        ttk.Button(
            frame,
            text="Choose image...",
            command=choose_icon,
        ).grid(row=2, column=0, sticky="ew", padx=(0, 5))
        ttk.Button(
            frame,
            text="Reset to default",
            command=reset_icon,
        ).grid(row=2, column=1, sticky="ew", padx=(5, 0))
        ttk.Checkbutton(
            frame,
            text="Save as override (instead of database-ID copies)",
            variable=use_override,
        ).grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Label(
            frame,
            text=(
                "Icons are saved as 64x64 WebP files for this item and colour."
            ),
            wraplength=300,
            style="Muted.TLabel",
        ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 0))
        update_preview()

    def _icon_override_key(self, item_id, colour_id):
        return f"{item_id}:{colour_id if colour_id is not None else '*'}"

    def _load_icon_overrides(self):
        if self.icon_overrides is not None:
            return self.icon_overrides
        override_path = ICON_DIRECTORY / "icon_overrides.json"
        if not override_path.is_file():
            self.icon_overrides = {}
            return self.icon_overrides
        with override_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        if (
            not isinstance(data, dict)
            or data.get("version") != 1
            or not isinstance(data.get("overrides"), dict)
            or any(
                not isinstance(key, str) or not isinstance(value, str)
                for key, value in data["overrides"].items()
            )
        ):
            raise ValueError(f"Invalid icon override file: {override_path}")
        self.icon_overrides = data["overrides"]
        return self.icon_overrides

    def _write_icon_overrides(self):
        override_path = ICON_DIRECTORY / "icon_overrides.json"
        override_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = override_path.with_suffix(".json.tmp")
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(
                {"version": 1, "overrides": self.icon_overrides},
                file,
                ensure_ascii=False,
                indent=2,
            )
            file.write("\n")
        temporary_path.replace(override_path)

    def _save_custom_icon(self, item_id, colour_id, source_path):
        key = self._icon_override_key(item_id, colour_id)
        filename_colour = colour_id if colour_id is not None else "default"
        relative_path = Path("custom") / f"{item_id}-{filename_colour}.webp"
        destination = ICON_DIRECTORY / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = destination.with_name(
            f"{destination.stem}.tmp.webp"
        )
        try:
            with Image.open(source_path) as source:
                image = ImageOps.fit(
                    source.convert("RGBA"),
                    (ICON_SIZE, ICON_SIZE),
                    method=Image.Resampling.LANCZOS,
                )
                image.save(temporary_path, format="WEBP", quality=90)
            temporary_path.replace(destination)
        except (OSError, ValueError) as error:
            temporary_path.unlink(missing_ok=True)
            raise ValueError(f"Could not read image {source_path}: {error}") from error

        self._load_icon_overrides()[key] = relative_path.as_posix()
        self._write_icon_overrides()

    def _save_item_icon(self, item, colour_id, source_path, use_override):
        if use_override:
            self._save_custom_icon(item["item_id"], colour_id, source_path)
            return
        part_ids = [
            part["id"] for part in item.get("coverage_parts", [])
        ]
        if not part_ids and item.get("anchor_part_id") is not None:
            part_ids.append(item["anchor_part_id"])
        if not part_ids:
            raise ValueError("This item has no body-part location for its icon.")
        filename_colour = colour_id if colour_id is not None else "default"
        image_bytes = self._read_resized_icon(source_path)
        for part_id in part_ids:
            destination_directory = (
                ICON_DIRECTORY
                / "by_id"
                / str(part_id)
                / str(item["item_id"])
            )
            destination_directory.mkdir(parents=True, exist_ok=True)
            destination = (
                destination_directory
                / f"{item['item_id']}-{filename_colour}.webp"
            )
            destination.write_bytes(image_bytes)

    def _read_resized_icon(self, source_path):
        from io import BytesIO

        with Image.open(source_path) as source:
            image = ImageOps.fit(
                source.convert("RGBA"),
                (ICON_SIZE, ICON_SIZE),
                method=Image.Resampling.LANCZOS,
            )
            output = BytesIO()
            image.save(output, format="WEBP", quality=90)
        return output.getvalue()

    def _remove_database_icon(self, item, colour_id):
        part_ids = [
            part["id"] for part in item.get("coverage_parts", [])
        ]
        if not part_ids and item.get("anchor_part_id") is not None:
            part_ids.append(item["anchor_part_id"])
        filename_colour = colour_id if colour_id is not None else "default"
        for part_id in part_ids:
            path = (
                ICON_DIRECTORY
                / "by_id"
                / str(part_id)
                / str(item["item_id"])
                / f"{item['item_id']}-{filename_colour}.webp"
            )
            path.unlink(missing_ok=True)

    def _remove_custom_icon(self, item_id, colour_id):
        overrides = self._load_icon_overrides()
        key = self._icon_override_key(item_id, colour_id)
        if key not in overrides and colour_id is not None:
            key = self._icon_override_key(item_id, None)
        if key in overrides:
            relative_path = Path(overrides[key])
            if relative_path.is_absolute() or ".." in relative_path.parts:
                raise ValueError("Icon overrides must use paths inside the icons folder.")
            path = (ICON_DIRECTORY / relative_path).resolve()
            if not path.is_relative_to(ICON_DIRECTORY.resolve()):
                raise ValueError("Icon overrides must use paths inside the icons folder.")
            path.unlink(missing_ok=True)
            del overrides[key]
            self._write_icon_overrides()

    def _refresh_icons_after_edit(self):
        self.icon_images.clear()
        self.icon_overrides = None
        self.refresh_items()
        self._refresh_loadout()

    def _custom_icon_path(self, item_id, colour_id):
        overrides = self._load_icon_overrides()
        for key in (
            self._icon_override_key(item_id, colour_id),
            self._icon_override_key(item_id, None),
        ):
            relative_path = overrides.get(key)
            if relative_path is None:
                continue
            candidate = Path(relative_path)
            if candidate.is_absolute() or ".." in candidate.parts:
                raise ValueError("Icon overrides must use paths inside the icons folder.")
            path = (ICON_DIRECTORY / candidate).resolve()
            if not path.is_relative_to(ICON_DIRECTORY.resolve()):
                raise ValueError("Icon overrides must use paths inside the icons folder.")
            return path
        return None

    def _show_slot_hover(self, part_id, event):
        self._cancel_slot_hover_close()
        if self.slot_hover_part_id == part_id and self.slot_hover_window is not None:
            return
        self._close_slot_hover()
        items = self._items_for_part(part_id)
        if not items:
            return

        popup = tk.Toplevel(self.root)
        popup.wm_overrideredirect(True)
        popup.configure(bg=PANEL)
        self.slot_hover_window = popup
        self.slot_hover_part_id = part_id
        self.hover_icon_refs = []

        frame = tk.Frame(
            popup,
            bg=PANEL,
            bd=1,
            relief="solid",
            highlightthickness=1,
            highlightbackground=ACCENT,
        )
        frame.pack(fill="both", expand=True)
        tk.Label(
            frame,
            text=(
                f"{self._body_part_label(part_id)} - "
                f"{len(items)} equipped layer{'s' if len(items) != 1 else ''}"
            ),
            bg=PANEL,
            fg=ACCENT,
            font=(self.ui_font_family, 10, "bold"),
            anchor="w",
            padx=8,
            pady=6,
        ).pack(fill="x")

        for item in items:
            variant = item.get("variant")
            row = tk.Frame(frame, bg=SLOT_BACKGROUND, padx=6, pady=5)
            row.pack(fill="x", padx=5, pady=2)
            colour_id = variant["colour_id"] if variant is not None else None
            photo = self._icon_for_item(
                item,
                colour_id,
                variant.get("item_uid") if variant is not None else None,
            )
            self.hover_icon_refs.append(photo)
            tk.Label(row, image=photo, bg=SLOT_BACKGROUND).pack(
                side="left",
                padx=(0, 8),
            )
            details = tk.Frame(row, bg=SLOT_BACKGROUND)
            details.pack(side="left", fill="both", expand=True)
            quality_id = variant["quality_id"] if variant is not None else None
            quality_name = (
                self.lookup_names["quality"][quality_id]
                if quality_id is not None
                else "No stats"
            )
            tk.Label(
                details,
                text=item["display_name"],
                bg=SLOT_BACKGROUND,
                fg=TEXT,
                font=(self.ui_font_family, 9, "bold"),
                anchor="w",
            ).pack(fill="x")
            tk.Label(
                details,
                text=(
                    f"Layer {item['layer_id']} · {quality_name} · "
                    f"{self.lookup_names['thickness'][variant['thickness_id']]}"
                    if variant is not None
                    else f"Layer {item['layer_id']} · Variant data unavailable"
                ),
                bg=SLOT_BACKGROUND,
                fg=QUALITY_COLOURS.get(quality_id, MUTED_TEXT),
                font=(self.ui_font_family, 8),
                anchor="w",
            ).pack(fill="x")
            colour_row = tk.Frame(details, bg=SLOT_BACKGROUND)
            colour_row.pack(fill="x", pady=(2, 0))
            if variant is not None:
                colour_name = self.lookup_names["colour"][variant["colour_id"]]
                tk.Label(
                    colour_row,
                    bg=self._colour_hex(variant["colour_id"]),
                    width=3,
                    relief="solid",
                    bd=1,
                ).pack(side="left", padx=(0, 5))
            else:
                colour_name = "No colour data"
            tk.Label(
                colour_row,
                text=colour_name,
                bg=SLOT_BACKGROUND,
                fg=TEXT,
                font=(self.ui_font_family, 8),
                anchor="w",
            ).pack(side="left")

        self._bind_slot_hover_events(popup)
        popup.update_idletasks()
        x = min(
            event.x_root + 12,
            self.root.winfo_screenwidth() - popup.winfo_reqwidth() - 8,
        )
        y = min(
            event.y_root + 12,
            self.root.winfo_screenheight() - popup.winfo_reqheight() - 8,
        )
        popup.geometry(f"+{max(x, 8)}+{max(y, 8)}")

    def _start_catalog_drag(self, event):
        row_id = self.item_tree.identify_row(event.y)
        if row_id in self.catalog_variant_items:
            item_id, variant = self.catalog_variant_items[row_id]
            self.drag_data = {
                "source": "catalog",
                "item": self.items[item_id],
                "variant": variant,
            }
        elif row_id.isdigit() and int(row_id) in self.items:
            item = self.items[int(row_id)]
            variant = (
                self.selected_variant
                if self.selected_source == "catalog"
                and self.selected_item_id == item["item_id"]
                else self._default_variant_for_item(item)
            )
            self.drag_data = {
                "source": "catalog",
                "item": item,
                "variant": variant,
            }
        else:
            self.drag_data = None
            return
        self.drag_origin = (event.x_root, event.y_root)
        self.drag_data["widget"] = event.widget
        self.drag_active = False

    def _start_slot_drag(self, part_id, event):
        item = self._top_item_for_part(part_id)
        self.drag_data = {
            "source": "slot",
            "item": item,
            "part_id": part_id,
            "widget": event.widget,
        }
        self.drag_origin = (event.x_root, event.y_root)
        self.drag_active = False

    def _start_loadout_row_drag(self, event):
        row_id = self.slot_items.identify_row(event.y)
        if not row_id.isdigit() or self.selected_slot is None:
            self.drag_data = None
            return
        item_id = int(row_id)
        item = next(
            (
                equipped
                for equipped in self.loadout[self.selected_slot].values()
                if equipped["item_id"] == item_id
            ),
            None,
        )
        if item is None:
            self.drag_data = None
            return
        self.drag_data = {
            "source": "loadout",
            "item": item,
            "part_id": self.selected_slot,
            "widget": event.widget,
        }
        self.drag_origin = (event.x_root, event.y_root)
        self.drag_active = False

    def _on_drag_motion(self, event):
        if self.drag_data is None or self.drag_origin is None:
            return
        dx = event.x_root - self.drag_origin[0]
        dy = event.y_root - self.drag_origin[1]
        if dx * dx + dy * dy >= 25:
            self.drag_active = True
            self.root.configure(cursor="hand2")

    def _finish_drag(self, event):
        if self.drag_data is None:
            return
        drag_data = self.drag_data
        active = self.drag_active
        self.drag_data = None
        self.drag_origin = None
        self.drag_active = False
        self.root.configure(cursor="")
        if not active:
            if drag_data["source"] == "slot":
                self.select_slot(drag_data["part_id"], toggle=True)
            return

        target = self.root.winfo_containing(event.x_root, event.y_root)
        if drag_data["source"] == "catalog":
            target_part_id = self._slot_id_for_widget(target)
            if target_part_id is not None:
                self._drop_catalog_item(drag_data, target_part_id)
        elif (
            drag_data["item"] is not None
            and target is self.item_tree
        ):
            self._remove_equipped_item(drag_data["item"])
            self._refresh_loadout()
            self.refresh_items()
        return "break"

    def _slot_id_for_widget(self, widget):
        while widget is not None:
            part_id = next(
                (
                    part_id
                    for part_id, slot_frame in self.slot_buttons.items()
                    if widget is slot_frame
                ),
                None,
            )
            if part_id is not None:
                return part_id
            widget = getattr(widget, "master", None)
        return None

    def _drop_catalog_item(self, drag_data, part_id):
        item = drag_data["item"]
        variant = drag_data["variant"]
        if (
            variant is None
            or item["anchor_part_id"] != part_id
            or not self._item_is_available(item)
            or any(
                equipped["item_id"] == item["item_id"]
                for equipped in self._equipped_items()
            )
        ):
            return
        parent = self._find_equipped_parent(item["category"])
        if (
            item["category"] in DEPENDENT_PARENT_BY_CATEGORY
            and parent is None
        ):
            return
        if self._equip_item(item, parent, variant):
            self.select_slot(part_id)


