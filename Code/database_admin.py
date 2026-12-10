import csv
import re
import sqlite3
import statistics
from pathlib import Path

from Code.icon_mapping import load_icon_name_mappings, normalize_item_name


CATEGORY_RULES = (
    ("Aventail", ("aventail",)),
    ("Besagew", ("besagew",)),
    ("Plate Jaws", ("plate jaws",)),
    ("Couters", ("couter",)),
    ("Rerebraces", ("rerebrace",)),
    ("Vambraces", ("vambrace",)),
    ("Spaulders", ("spaulder",)),
    ("Gauntlets", ("gauntlet",)),
    ("Faulds", ("fauld",)),
    ("Culets", ("culet",)),
    ("Tassets", ("tasset",)),
    ("Cuisses", ("cuisse",)),
    ("Polyens", ("poleyn", "polyen")),
    ("Greaves", ("greave",)),
    ("Sabatons", ("sabaton",)),
    ("Spurs", ("spur",)),
    ("Cuirass", ("cuirass", "breastplate")),
    ("Collar", ("collar", "gorget")),
    ("Gloves", ("glove", "mitten", "hand wrap")),
    ("Shoes", ("boot", "shoe")),
    ("Lower Garment", ("hose", "chausses")),
    ("Maille", ("maille", "hauberk", "haubergeon")),
    ("Outer Garment", ("waffenrock", "vrysoun")),
)
MATERIAL_RULES = (
    ("Brigandine", 5),
    ("Maille", 2),
    ("Metal Scale", 3),
    ("Scale", 3),
    ("Plate", 4),
    ("Leather", 6),
    ("Cloth", 1),
)


def _contains_word_or_phrase(value, phrase):
    return re.search(
        rf"(?<![a-z]){re.escape(phrase.casefold())}(?:s|es)?(?![a-z])",
        value.casefold(),
    ) is not None


def _item_identity_keys(connection):
    keys = set()
    rows = connection.execute(
        """
        SELECT i.name AS item_name, p.name AS parent_name, s.name AS style_name,
               d.name AS tier_name
        FROM Item AS i
        LEFT JOIN ParentItem AS p ON p.parentItemId = i.parentItemId
        LEFT JOIN Style AS s ON s.styleId = i.styleId
        LEFT JOIN DesignTier AS d ON d.tierId = i.tierId
        """
    )
    for row in rows:
        item_name, parent_name, style_name, tier_name = (
            row["item_name"] or "",
            row["parent_name"] or "",
            row["style_name"] or "",
            row["tier_name"] or "",
        )
        for parts in (
            (item_name,),
            (parent_name, item_name),
            (style_name, parent_name),
            (style_name, item_name),
            (tier_name, parent_name),
            (tier_name, item_name),
            (style_name, tier_name, parent_name),
            (style_name, tier_name, item_name),
        ):
            key = normalize_item_name(" ".join(part for part in parts if part))
            if key:
                keys.add(key)
    return keys


def _category_profiles(connection):
    profiles = {}
    categories = {
        row["name"]: row["categoryId"]
        for row in connection.execute("SELECT categoryId, name FROM Category")
    }
    rows = connection.execute(
        """
        SELECT c.categoryId, i.materialId, i.coverageId, i.areaM2
        FROM Item AS i
        JOIN Category AS c ON c.categoryId = i.categoryId
        ORDER BY c.categoryId, i.itemId
        """
    )
    for row in rows:
        profile = profiles.setdefault(
            row["categoryId"],
            {"materials": set(), "coverages": set(), "areas": {}},
        )
        profile["materials"].add(row["materialId"])
        profile["coverages"].add(row["coverageId"])
        profile["areas"].setdefault(row["materialId"], []).append(row["areaM2"])

    materials = {
        row["materialId"]: row["name"]
        for row in connection.execute("SELECT materialId, name FROM Material")
    }
    styles = connection.execute(
        "SELECT styleId, name, tierId FROM Style ORDER BY length(name) DESC"
    ).fetchall()
    return categories, profiles, materials, styles


def _infer_item(name, categories, profiles, materials, styles):
    normalized_name = name.casefold()
    category_name = next(
        (
            category
            for category, phrases in CATEGORY_RULES
            if any(_contains_word_or_phrase(normalized_name, phrase) for phrase in phrases)
        ),
        None,
    )
    if category_name is None:
        return None, "No unique category rule matched this name."
    category_id = categories.get(category_name)
    if category_id is None:
        return None, f"Category '{category_name}' is not in the database."

    profile = profiles.get(category_id)
    if profile is None or len(profile["coverages"]) != 1:
        return None, f"Category '{category_name}' has no unique coverage mapping."
    coverage_id = next(iter(profile["coverages"]))

    explicit_material = next(
        (
            material_id
            for material_phrase, material_id in MATERIAL_RULES
            if _contains_word_or_phrase(normalized_name, material_phrase)
        ),
        None,
    )
    if explicit_material is None and category_name == "Shoes":
        if _contains_word_or_phrase(normalized_name, "boot"):
            explicit_material = 6
    material_name_by_id = {material_id: value for material_id, value in materials.items()}
    if explicit_material is not None:
        material_id = explicit_material
        if material_id not in materials:
            return None, f"Material ID {material_id} is not in the database."
        reason = "Material inferred from the item name."
    elif len(profile["materials"]) == 1:
        material_id = next(iter(profile["materials"]))
        reason = "Material inferred from the only material used in this category."
    else:
        return None, f"Category '{category_name}' uses multiple materials."

    areas = profile["areas"].get(material_id, [])
    if not areas:
        areas = [
            area
            for material_areas in profile["areas"].values()
            for area in material_areas
        ]
    if not areas:
        return None, f"No existing area values are available for '{category_name}'."
    area = float(statistics.median(areas))
    style = next(
        (candidate for candidate in styles if _contains_word_or_phrase(name, candidate["name"])),
        None,
    )
    tier_id = style["tierId"] if style else 2
    note = (
        f"Predicted entry from icon mapping. Category={category_name}; "
        f"material={material_name_by_id[material_id]}; coverageId={coverage_id}; "
        f"areaM2={area:g} (category median); "
        f"{reason} Style/tier inferred from name when available."
    )
    return {
        "name": name,
        "category_id": category_id,
        "material_id": material_id,
        "tier_id": tier_id,
        "style_id": style["styleId"] if style else None,
        "coverage_id": coverage_id,
        "area_m2": area,
        "can_coat_of_arms": 0,
        "can_aventail": 0,
        "note": note,
    }, None


def analyze_icon_items(database_path, mapping_path):
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        existing_names = _item_identity_keys(connection)
        categories, profiles, materials, styles = _category_profiles(connection)
        mappings = load_icon_name_mappings(mapping_path)
        results = []
        for normalized_name, mapping in sorted(mappings.items()):
            if normalized_name in existing_names:
                results.append(
                    {
                        "name": mapping["name"],
                        "icon_ids": mapping["icon_ids"],
                        "status": "exists",
                        "reason": "Matched an existing item identity.",
                        "record": None,
                    }
                )
                continue
            record, reason = _infer_item(
                mapping["name"],
                categories,
                profiles,
                materials,
                styles,
            )
            results.append(
                {
                    "name": mapping["name"],
                    "icon_ids": mapping["icon_ids"],
                    "status": "predicted" if record else "review",
                    "reason": record["note"] if record else reason,
                    "record": record,
                }
            )
        return results
    finally:
        connection.close()


def write_icon_item_report(results, report_path):
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("w", encoding="utf-8-sig", newline="") as report:
        writer = csv.DictWriter(
            report,
            fieldnames=("item_name", "icon_ids", "status", "reason"),
        )
        writer.writeheader()
        for result in results:
            writer.writerow(
                {
                    "item_name": result["name"],
                    "icon_ids": "; ".join(result["icon_ids"]),
                    "status": result["status"],
                    "reason": result["reason"],
                }
            )


def add_predicted_icon_items(database_path, results):
    connection = sqlite3.connect(database_path)
    try:
        connection.execute("BEGIN")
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
        next_item_id = connection.execute(
            "SELECT COALESCE(MAX(itemId), 0) + 1 FROM Item"
        ).fetchone()[0]
        inserted = []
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
                    record["coverage_id"],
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
            inserted.append(next_item_id)
            next_item_id += 1
        connection.commit()
        return inserted
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
