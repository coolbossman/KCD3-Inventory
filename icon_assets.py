import csv
import math
import re
import shutil
import sqlite3
import statistics
from pathlib import Path

from icon_mapping import load_icon_mapping_records, normalize_item_name


DATABASE_ICON_DIRECTORY = "by_id"
REPORT_FIELDS = (
    "name",
    "icon_ids",
    "status",
    "item_id",
    "category",
    "material",
    "coverage_id",
    "reason",
)


def _tokens(value):
    tokens = set(re.findall(r"[a-z0-9]+", str(value).casefold()))
    if "nuremberg" in tokens:
        tokens.remove("nuremberg")
        tokens.add("nuremburg")
    return tokens


def _mapping_rows(mapping_path):
    grouped = {}
    for row in load_icon_mapping_records(mapping_path):
        key = normalize_item_name(row["name"])
        entry = grouped.setdefault(
            key,
            {"name": row["name"], "icon_ids": set(), "descriptions": set()},
        )
        entry["icon_ids"].add(row["icon_id"])
        if row["description"]:
            entry["descriptions"].add(row["description"])
    return [
        {
            "name": item["name"],
            "icon_ids": sorted(item["icon_ids"], key=str.casefold),
            "description": " ".join(sorted(item["descriptions"])),
        }
        for item in grouped.values()
    ]


def _infer_category(name, description, icon_ids, category_ids):
    text = f"{name} {description}".casefold()
    icon_names = " ".join(icon_ids).casefold()
    rules = (
        ("Spaulders", ("spaulder",)),
        ("Rerebraces", ("rerebrace",)),
        ("Vambraces", ("vambrace",)),
        ("Couters", ("couter",)),
        ("Gauntlets", ("gauntlet",)),
        ("Faulds", ("fauld",)),
        ("Culets", ("culet",)),
        ("Tassets", ("tasset",)),
        ("Cuisses", ("cuisse",)),
        ("Polyens", ("poleyn", "polyen")),
        ("Greaves", ("greave",)),
        ("Sabatons", ("sabaton",)),
        ("Spurs", ("spur",)),
        ("Besagew", ("besagew",)),
        ("Cuirass", ("cuirass", "breastplate")),
        ("Shoes", ("boot", "shoe")),
        ("Gloves", ("glove", "mitten", "hand wrap", "handwrap")),
        ("Lower Garment", ("hose", "chausses")),
        ("Collar", ("collar", "gorget")),
        ("Helmet", ("helmet", "bascinet", "kettle hat", "kettle-hat",
                    "skullcap", "cap", "hat", "bycocket", "chaperon",
                    "cervelliere", "mask", "headscarf", "scarf",
                    "judenhut", "juden hut")),
        ("Hood", ("hood", "coif")),
    )
    for category, phrases in rules:
        if category in category_ids and any(phrase in text for phrase in phrases):
            return category

    if "brigandinearm" in icon_names:
        for category in ("Spaulders", "Rerebraces", "Vambraces"):
            if category.casefold()[:-1] in text:
                return category
    if icon_names.startswith("brigandine"):
        return "Cuirass" if "Cuirass" in category_ids else None
    if "caftan" in text:
        return "Outer Garment" if "outer" in name.casefold() else "Upper Garment"
    if "tunic" in text:
        return "Upper Garment"
    if "waffenrock" in text:
        return "Outer Garment"
    if "maille coif" in text:
        return "Hood"
    return None


def _infer_material(name, description, icon_ids, category):
    text = f"{name} {description}".casefold()
    for phrase, material_name in (
        ("brigandine", "Brigandine"),
        ("maille", "Maille"),
        ("metal scale", "Metal Scale"),
        ("scale", "Metal Scale"),
        ("plate", "Plate"),
        ("leather", "Leather"),
    ):
        if phrase in text:
            return material_name

    icon_names = " ".join(icon_ids).casefold()
    if category == "Helmet" and any(
        name in icon_names for name in ("bascinet", "kettlehat", "skullcap")
    ):
        return "Plate"
    if category == "Shoes":
        return "Leather"
    if category == "Gloves" and "hand wrap" not in text and "handwrap" not in text:
        return "Leather"
    return "Cloth"


def _infer_coverage(
    name,
    description,
    icon_ids,
    category,
    category_id,
    profiles,
    coverage_ids,
):
    text = f"{name} {description}".casefold()
    if category == "Helmet":
        return 1, None
    if category == "Hood":
        return (1 if "coif" in text else 2), None
    if category == "Shoes":
        return 19, None
    if category == "Gloves":
        return 12, None
    if category in ("Upper Garment", "Outer Garment"):
        if "gown" in text or ("caftan" in text and "long" in text):
            return 22, None
        if "waffenrock" in text:
            parts = set()
            if "torso" in text:
                parts.add(3)
            if "waist" in text:
                parts.add(9)
            if "shoulder" in text:
                parts.add(4)
            if parts == {3, 9}:
                return 15, None
            if parts == {3, 4, 9}:
                return None, {"name": "Waffenrock", "body_part_ids": (3, 4, 9)}
            return 5, None
        if "t-shirt" in text:
            return 4, None
        if "long shirt" in text:
            return 6, None
        return 5, None

    profile = profiles.get(category_id)
    if profile and len(profile["coverages"]) == 1:
        return next(iter(profile["coverages"])), None
    if profile and 0 in profile["coverages"] and category in (
        "Faulds",
        "Culets",
        "Tassets",
    ):
        return 0, None
    category_coverage = {
        "Cuirass": 8,
        "Lower Garment": 13,
        "Sabatons": 19,
        "Spurs": 19,
        "Besagew": 0,
    }
    value = category_coverage.get(category)
    return (value, None) if value in coverage_ids else (None, None)


def _identity_tokens(item):
    return _tokens(
        " ".join(
            str(item.get(key) or "")
            for key in ("name", "parent_name", "style_name", "category", "material")
        )
    )


def analyze_database_icon_import(database_path, mapping_path):
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        categories = {
            row["name"]: row["categoryId"]
            for row in connection.execute("SELECT categoryId, name FROM Category")
        }
        materials = {
            row["name"]: row["materialId"]
            for row in connection.execute("SELECT materialId, name FROM Material")
        }
        category_profiles = {}
        for row in connection.execute(
            """
            SELECT categoryId, materialId, coverageId, areaM2
            FROM Item ORDER BY itemId
            """
        ):
            profile = category_profiles.setdefault(
                row["categoryId"],
                {"materials": set(), "coverages": set(), "areas": {}},
            )
            profile["materials"].add(row["materialId"])
            profile["coverages"].add(row["coverageId"])
            profile["areas"].setdefault(row["materialId"], []).append(row["areaM2"])
            profile.setdefault("areas_by_coverage", {}).setdefault(
                (row["materialId"], row["coverageId"]),
                [],
            ).append(row["areaM2"])
        category_by_name = {
            name: {
                "materials": {
                    materials[row["name"]]
                    for row in connection.execute(
                        """
                        SELECT DISTINCT m.name FROM Item i
                        JOIN Material m ON m.materialId = i.materialId
                        WHERE i.categoryId = ?
                        """,
                        (category_id,),
                    )
                },
                "coverages": category_profiles.get(category_id, {}).get(
                    "coverages", set()
                ),
                "areas": category_profiles.get(category_id, {}).get("areas", {}),
                "areas_by_coverage": category_profiles.get(category_id, {}).get(
                    "areas_by_coverage", {}
                ),
            }
            for name, category_id in categories.items()
        }
        items = []
        estimated_items = {}
        for row in connection.execute(
            "SELECT itemId, estimateNote FROM ItemEstimate"
        ):
            estimated_items[row["itemId"]] = row["estimateNote"]
        for row in connection.execute(
            """
            SELECT i.itemId, i.name, p.name AS parent_name, s.name AS style_name,
                   c.name AS category, m.name AS material, i.areaM2, i.tierId,
                   i.styleId, i.coverageId
            FROM Item i
            JOIN Category c ON c.categoryId = i.categoryId
            JOIN Material m ON m.materialId = i.materialId
            LEFT JOIN ParentItem p ON p.parentItemId = i.parentItemId
            LEFT JOIN Style s ON s.styleId = i.styleId
            ORDER BY i.itemId
            """
        ):
            item = dict(row)
            item["identity_tokens"] = _identity_tokens(item)
            items.append(item)

        styles = connection.execute(
            "SELECT styleId, name, tierId FROM Style ORDER BY length(name) DESC"
        ).fetchall()
        coverage_ids = {
            row["coverageId"]
            for row in connection.execute("SELECT DISTINCT coverageId FROM ItemCoverage")
        }
        results = []
        for mapping in _mapping_rows(mapping_path):
            name = mapping["name"]
            tokens = _tokens(name)
            category = _infer_category(
                name,
                mapping["description"],
                mapping["icon_ids"],
                categories,
            )
            exact_matches = [
                item
                for item in items
                if item["name"].casefold() == name.casefold()
            ]
            if len(exact_matches) == 1:
                item = exact_matches[0]
                estimate_note = estimated_items.get(item["itemId"])
                results.append(
                    {
                        **mapping,
                        "status": "predicted" if estimate_note else "exists",
                        "item_id": item["itemId"],
                        "category": item["category"],
                        "material": item["material"],
                        "coverage_id": item["coverageId"],
                        "reason": (
                            estimate_note
                            or "Matched an existing item by exact name."
                        ),
                        "record": None,
                    }
                )
                continue
            material = _infer_material(
                name,
                mapping["description"],
                mapping["icon_ids"],
                category,
            )
            candidates = [
                item
                for item in items
                if tokens.issubset(item["identity_tokens"])
                and (category is None or item["category"] == category)
                and (material is None or item["material"] == material)
            ]
            if len(candidates) == 1:
                item = candidates[0]
                results.append(
                    {
                        **mapping,
                        "status": "exists",
                        "item_id": item["itemId"],
                        "category": item["category"],
                        "material": item["material"],
                        "coverage_id": item["coverageId"],
                        "reason": "Matched an existing item by name, category, and material.",
                        "record": None,
                    }
                )
                continue

            if category is None or category not in categories:
                reason = "The mapping does not identify a supported item category."
                record = None
            elif material is None or material not in materials:
                reason = "The mapping does not identify a supported material."
                record = None
            else:
                category_profile = category_by_name[category]
                material_id = materials[material]
                coverage_id, new_coverage = _infer_coverage(
                    name,
                    mapping["description"],
                    mapping["icon_ids"],
                    category,
                    categories[category],
                    category_profiles,
                    coverage_ids,
                )
                area_values = category_profile["areas"].get(material_id, [])
                if coverage_id is not None:
                    area_values = category_profile.get(
                        "areas_by_coverage", {}
                    ).get((material_id, coverage_id), area_values)
                if not area_values:
                    area_values = [
                        area
                        for material_areas in category_profile["areas"].values()
                        for area in material_areas
                    ]
                if not area_values or coverage_id is None and new_coverage is None:
                    reason = "Could not infer area or coverage from the mapping."
                    record = None
                else:
                    style = next(
                        (
                            candidate
                            for candidate in styles
                            if _tokens(candidate["name"]).issubset(tokens)
                        ),
                        None,
                    )
                    area = float(statistics.median(area_values))
                    note = (
                        f"Estimated from iconid2 mapping. Category={category}; "
                        f"material={material}; coverageId={coverage_id or 'new'}; "
                        f"areaM2={area:g} (category/material median)."
                    )
                    if mapping["description"]:
                        note += f" Mapping notes: {mapping['description']}"
                    record = {
                        "name": name,
                        "category_id": categories[category],
                        "material_id": material_id,
                        "tier_id": style["tierId"] if style else 2,
                        "style_id": style["styleId"] if style else None,
                        "coverage_id": coverage_id,
                        "new_coverage": new_coverage,
                        "area_m2": area,
                        "can_coat_of_arms": 0,
                        "can_aventail": int("aventail" in name.casefold()),
                        "note": note,
                    }
                    reason = note
            results.append(
                {
                    **mapping,
                    "status": "predicted" if record else "review",
                    "item_id": None,
                    "category": category or "",
                    "material": material or "",
                    "coverage_id": (
                        record["coverage_id"] if record is not None else None
                    ),
                    "reason": reason,
                    "record": record,
                }
            )
        return results
    finally:
        connection.close()


def add_database_icon_items(database_path, results):
    connection = sqlite3.connect(database_path)
    inserted = []
    try:
        connection.execute("BEGIN")
        next_item_id = connection.execute(
            "SELECT COALESCE(MAX(itemId), 0) + 1 FROM Item"
        ).fetchone()[0]
        next_coverage_id = connection.execute(
            "SELECT COALESCE(MAX(coverageId), 0) + 1 FROM ItemCoverage"
        ).fetchone()[0]
        coverage_ids = {}
        for result in results:
            record = result.get("record")
            if record is None:
                continue
            if connection.execute(
                "SELECT 1 FROM Item WHERE lower(name) = lower(?)",
                (record["name"],),
            ).fetchone():
                result["status"] = "exists"
                result["reason"] = "Item name was already present when importing."
                result["record"] = None
                continue

            new_coverage = record.get("new_coverage")
            coverage_id = record["coverage_id"]
            if new_coverage is not None:
                key = (
                    new_coverage["name"],
                    tuple(new_coverage["body_part_ids"]),
                )
                coverage_id = coverage_ids.get(key)
                if coverage_id is None:
                    coverage_id = next_coverage_id
                    next_coverage_id += 1
                    coverage_ids[key] = coverage_id
                    for body_part_id in new_coverage["body_part_ids"]:
                        connection.execute(
                            """
                            INSERT INTO ItemCoverage
                                (coverageId, bodyPartId, coverageName)
                            VALUES (?, ?, ?)
                            """,
                            (coverage_id, body_part_id, new_coverage["name"]),
                        )

            connection.execute(
                """
                INSERT INTO Item (
                    itemId, name, categoryId, materialId, tierId_defunc,
                    styleId, parentItemId, canCoatOfArms, areaM2, tierId,
                    coverageId, canAventail
                ) VALUES (?, ?, ?, ?, NULL, ?, NULL, ?, ?, ?, ?, ?)
                """,
                (
                    next_item_id,
                    record["name"],
                    record["category_id"],
                    record["material_id"],
                    record["style_id"],
                    record["can_coat_of_arms"],
                    record["area_m2"],
                    record["tier_id"],
                    coverage_id,
                    record["can_aventail"],
                ),
            )
            connection.execute(
                """
                INSERT INTO ItemEstimate (itemId, mappingName, iconIds, estimateNote)
                VALUES (?, ?, ?, ?)
                """,
                (
                    next_item_id,
                    record["name"],
                    "; ".join(result["icon_ids"]),
                    record["note"],
                ),
            )
            result["status"] = "predicted"
            result["item_id"] = next_item_id
            result["coverage_id"] = coverage_id
            inserted.append(next_item_id)
            next_item_id += 1
        connection.commit()
        return inserted
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def write_database_icon_report(results, report_path):
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=REPORT_FIELDS)
        writer.writeheader()
        for result in results:
            writer.writerow(
                {
                    "name": result["name"],
                    "icon_ids": "; ".join(result["icon_ids"]),
                    "status": result["status"],
                    "item_id": result.get("item_id") or "",
                    "category": result.get("category") or "",
                    "material": result.get("material") or "",
                    "coverage_id": result.get("coverage_id") or "",
                    "reason": result["reason"],
                }
            )


def _rgb_to_lab(rgb):
    def linear(channel):
        channel = channel / 255.0
        return (
            ((channel + 0.055) / 1.055) ** 2.4
            if channel > 0.04045
            else channel / 12.92
        )

    red, green, blue = (linear(channel) for channel in rgb)
    x = (red * 0.4124564 + green * 0.3575761 + blue * 0.1804375) / 0.95047
    y = (red * 0.2126729 + green * 0.7151522 + blue * 0.0721750)
    z = (red * 0.0193339 + green * 0.1191920 + blue * 0.9503041) / 1.08883

    def pivot(value):
        return value ** (1 / 3) if value > 0.008856 else 7.787 * value + 16 / 116

    fx, fy, fz = pivot(x), pivot(y), pivot(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def _average_icon_rgb(path):
    from PIL import Image

    with Image.open(path) as source:
        image = source.convert("RGBA")
        pixels = list(image.getdata())
    red = green = blue = weight = 0
    for pixel_red, pixel_green, pixel_blue, alpha in pixels:
        if alpha < 32:
            continue
        red += pixel_red * alpha
        green += pixel_green * alpha
        blue += pixel_blue * alpha
        weight += alpha
    if weight == 0:
        raise ValueError(f"Icon has no visible pixels: {path}")
    return (red // weight, green // weight, blue // weight)


def _item_parts(database_path):
    with sqlite3.connect(database_path) as connection:
        items = connection.execute(
            """
            SELECT i.itemId, i.materialId, i.coverageId, c.categoryId
            FROM Item i JOIN Category c ON c.categoryId = i.categoryId
            """
        ).fetchall()
        material_colours = {}
        for material_id, colour_id, hexcode in connection.execute(
            """
            SELECT mc.materialId, c.colourId, c.HEXCODE
            FROM MaterialColour mc JOIN Colour c ON c.colourId = mc.colourId
            ORDER BY mc.materialId, c.colourId
            """
        ):
            if re.fullmatch(r"[0-9a-fA-F]{6}", hexcode or ""):
                material_colours.setdefault(material_id, []).append(
                    (colour_id, _rgb_to_lab(tuple(bytes.fromhex(hexcode))))
                )
        coverage_parts = {}
        for coverage_id, body_part_id, sort_order in connection.execute(
            """
            SELECT ic.coverageId, ic.bodyPartId, bp.sortOrder
            FROM ItemCoverage ic JOIN BodyPart bp ON bp.bodyPartId = ic.bodyPartId
            ORDER BY bp.sortOrder
            """
        ):
            coverage_parts.setdefault(coverage_id, []).append(body_part_id)
        category_parts = {}
        for category_id, body_part_id, sort_order in connection.execute(
            """
            SELECT cc.categoryId, bp.bodyPartId, bp.sortOrder
            FROM CategoryCoverage cc JOIN BodyPart bp ON bp.bodyPartId = cc.bodyPartId
            ORDER BY bp.sortOrder
            """
        ):
            category_parts.setdefault(category_id, []).append(body_part_id)
    result = {}
    for item_id, material_id, coverage_id, category_id in items:
        parts = coverage_parts.get(coverage_id) or category_parts.get(category_id, [])
        result[item_id] = {
            "material_id": material_id,
            "colours": material_colours.get(material_id, []),
            "body_part_ids": parts,
        }
    return result


def generate_database_icon_assets(
    database_path,
    mapping_path,
    icon_directory,
    *,
    overwrite=False,
):
    """Create DB-ID paths and choose the closest source icon for each colour."""
    from PIL import Image, ImageOps

    icon_directory = Path(icon_directory)
    mappings_by_id = {}
    for mapping in _mapping_rows(mapping_path):
        for icon_id in mapping["icon_ids"]:
            mappings_by_id.setdefault(icon_id, []).append(mapping["name"])

    items = _item_parts(database_path)
    with sqlite3.connect(database_path) as connection:
        rows = connection.execute("SELECT itemId, name FROM Item").fetchall()
        items_by_id = {item_id: name for item_id, name in rows}

    analysis = analyze_database_icon_import(database_path, mapping_path)
    source_ids_by_item = {}
    for result in analysis:
        item_id = result.get("item_id")
        if item_id is None:
            continue
        source_ids_by_item.setdefault(item_id, set()).update(result["icon_ids"])
    for result in analysis:
        if result.get("item_id") is not None:
            continue
        item_name = normalize_item_name(result["name"])
        for item_id, name in items_by_id.items():
            if normalize_item_name(name) == item_name:
                source_ids_by_item.setdefault(item_id, set()).update(
                    result["icon_ids"]
                )

    source_files = {}
    for body_directory in icon_directory.iterdir():
        if not body_directory.is_dir() or body_directory.name in (
            "custom",
            DATABASE_ICON_DIRECTORY,
        ):
            continue
        for icon_id in body_directory.iterdir():
            if icon_id.is_dir():
                source_files.setdefault(icon_id.name, []).extend(
                    sorted(icon_id.glob("*.webp"))
                )

    reports = []
    rgb_cache = {}
    for item_id, icon_ids in source_ids_by_item.items():
        item_data = items.get(item_id)
        if item_data is None or not item_data["colours"]:
            continue
        candidates = [
            path
            for icon_id in sorted(icon_ids, key=str.casefold)
            for path in source_files.get(icon_id, [])
        ]
        if not candidates:
            reports.append((item_id, "no source image", 0))
            continue
        for path in candidates:
            if path not in rgb_cache:
                rgb_cache[path] = _rgb_to_lab(_average_icon_rgb(path))
        for colour_id, target_lab in item_data["colours"]:
            source = min(
                candidates,
                key=lambda path: sum(
                    (left - right) ** 2
                    for left, right in zip(rgb_cache[path], target_lab)
                ),
            )
            created = 0
            for body_part_id in item_data["body_part_ids"]:
                destination_directory = (
                    icon_directory
                    / DATABASE_ICON_DIRECTORY
                    / str(body_part_id)
                    / str(item_id)
                )
                destination_directory.mkdir(parents=True, exist_ok=True)
                destination = destination_directory / f"{item_id}-{colour_id}.webp"
                if destination.exists() and not overwrite:
                    continue
                with Image.open(source) as image:
                    resized = ImageOps.fit(
                        image.convert("RGBA"),
                        (64, 64),
                        method=Image.Resampling.LANCZOS,
                    )
                    resized.save(destination, format="WEBP", quality=95)
                created += 1
            reports.append(
                (
                    item_id,
                    "created" if created else "existing",
                    created or len(item_data["body_part_ids"]),
                )
            )
    return reports
