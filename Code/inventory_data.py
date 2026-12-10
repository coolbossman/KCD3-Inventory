import gzip
import json
import math
import sqlite3
import tempfile
from pathlib import Path

from Code.app_paths import APP_DIRECTORY, IS_FROZEN

DATABASE_PATH = APP_DIRECTORY / "db" / "KCD3item.db"
STATS_PATH = APP_DIRECTORY / "db" / "itemUID.parquet"
PACKAGED_STATS_PATH = APP_DIRECTORY / "db" / "itemUID.json.gz"
PACKAGED_STATS_VERSION = 1
STAT_COLUMNS = (
    "price",
    "durability",
    "massKg",
    "stabDef",
    "slashDef",
    "bludgeonDef",
)
ITEM_STATS_COLUMNS = (
    "itemUid",
    "itemId",
    "thicknessId",
    "qualityId",
    "colourId",
    "price",
    "durability",
    "massKg",
    "stabDef",
    "slashDef",
    "bludgeonDef",
)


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
                i.coverageId AS coverage_id,
                c.categoryId AS category_id,
                c.name AS category,
                c.layerId AS layer_id,
                l.name AS layer,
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
            JOIN Layer AS l ON l.layerId = c.layerId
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
        coverage_rows = connection.execute(
            """
            SELECT
                ic.coverageId AS coverage_id,
                ic.coverageName AS name,
                bp.bodyPartId AS body_part_id,
                bp.name AS body_part,
                bp.sortOrder AS sort_order
            FROM ItemCoverage AS ic
            LEFT JOIN BodyPart AS bp ON bp.bodyPartId = ic.bodyPartId
            ORDER BY bp.sortOrder
            """
        ).fetchall()
        category_coverage_rows = connection.execute(
            """
            SELECT
                cc.categoryId AS category_id,
                bp.bodyPartId AS body_part_id,
                bp.name AS body_part,
                bp.sortOrder AS sort_order
            FROM CategoryCoverage AS cc
            JOIN BodyPart AS bp ON bp.bodyPartId = cc.bodyPartId
            ORDER BY bp.sortOrder
            """
        ).fetchall()

    coverage_by_id = {}
    for row in coverage_rows:
        coverage = coverage_by_id.setdefault(
            row["coverage_id"], {"name": row["name"], "parts": []}
        )
        if row["body_part_id"] is not None:
            coverage["parts"].append(
                {
                    "id": row["body_part_id"],
                    "name": row["body_part"],
                    "sort_order": row["sort_order"],
                }
            )

    category_parts = {}
    for row in category_coverage_rows:
        category_parts.setdefault(row["category_id"], []).append(
            {
                "id": row["body_part_id"],
                "name": row["body_part"],
                "sort_order": row["sort_order"],
            }
        )

    items = []
    for row in rows:
        item = dict(row)
        coverage = coverage_by_id.get(item["coverage_id"], {})
        item["coverage_name"] = coverage.get("name", "Unmapped coverage")
        item["coverage_parts"] = coverage.get("parts", [])
        if not item["coverage_parts"]:
            item["coverage_parts"] = category_parts.get(item["category_id"], [])
        item["anchor_part_id"] = (
            item["coverage_parts"][0]["id"] if item["coverage_parts"] else None
        )
        items.append(item)
    return items


def load_body_parts(database_path=DATABASE_PATH):
    if not Path(database_path).is_file():
        raise FileNotFoundError(f"Database not found: {database_path}")
    with sqlite3.connect(database_path) as connection:
        rows = connection.execute(
            """
            SELECT bodyPartId, name, sortOrder
            FROM BodyPart
            ORDER BY sortOrder
            """
        ).fetchall()
    return [
        {"id": row[0], "name": row[1], "sort_order": row[2]} for row in rows
    ]


def _read_packaged_stats_cache(cache_path):
    required_columns = (
        "itemUid",
        "itemId",
        "qualityId",
        "thicknessId",
        "colourId",
        *STAT_COLUMNS,
    )
    required_column_set = set(required_columns)

    with gzip.open(cache_path, "rt", encoding="utf-8") as stats_file:
        cache = json.load(stats_file)
    if (
        not isinstance(cache, dict)
        or cache.get("version") != PACKAGED_STATS_VERSION
        or not isinstance(cache.get("columns"), list)
        or not isinstance(cache.get("rows"), list)
    ):
        raise ValueError(f"The packaged item stats cache is invalid: {cache_path}")
    missing_columns = required_column_set.difference(cache["columns"])
    if missing_columns:
        raise ValueError(
            "Item stats data is missing columns: "
            + ", ".join(sorted(missing_columns))
        )
    return cache["rows"]


def _read_parquet_stats(parquet_path):
    if not parquet_path.is_file():
        raise FileNotFoundError(f"Item stats parquet not found: {parquet_path}")
    import pyarrow.parquet as parquet

    table = parquet.read_table(parquet_path)
    required_columns = (
        "itemUid",
        "itemId",
        "qualityId",
        "thicknessId",
        "colourId",
        *STAT_COLUMNS,
    )
    missing_columns = set(required_columns).difference(table.column_names)
    if missing_columns:
        raise ValueError(
            "Item stats parquet is missing columns: "
            + ", ".join(sorted(missing_columns))
        )
    return table.select(required_columns).to_pylist()


def load_item_stats(parquet_path=STATS_PATH, database_path=DATABASE_PATH):
    parquet_path = Path(parquet_path)
    database_path = Path(database_path)
    if PACKAGED_STATS_PATH.is_file():
        rows = _read_packaged_stats_cache(PACKAGED_STATS_PATH)
    elif IS_FROZEN:
        raise FileNotFoundError(
            f"Packaged item stats cache not found: {PACKAGED_STATS_PATH}"
        )
    else:
        rows = _read_parquet_stats(parquet_path)

    if not database_path.is_file():
        raise FileNotFoundError(f"Database not found: {database_path}")
    with sqlite3.connect(database_path) as connection:
        quality_names = dict(
            connection.execute("SELECT qualityId, name FROM Quality").fetchall()
        )
        thickness_names = dict(
            connection.execute("SELECT thicknessId, name FROM Thickness").fetchall()
        )
        colour_names = dict(
            connection.execute("SELECT colourId, name FROM Colour").fetchall()
        )

    variants_by_item = {}
    for row in rows:
        variant = {
            "item_uid": str(row["itemUid"]),
            "quality_id": int(row["qualityId"]),
            "thickness_id": int(row["thicknessId"]),
            "colour_id": int(row["colourId"]),
            **{
                column: (
                    float(row[column])
                    if row[column] is not None
                    else math.nan
                )
                for column in STAT_COLUMNS
            },
        }
        variants_by_item.setdefault(int(row["itemId"]), []).append(variant)

    for variants in variants_by_item.values():
        variants.sort(
            key=lambda variant: (
                variant["thickness_id"],
                variant["quality_id"],
                variant["colour_id"],
            )
        )

    return variants_by_item, {
        "quality": quality_names,
        "thickness": thickness_names,
        "colour": colour_names,
    }


def _finite_or_none(value):
    return float(value) if math.isfinite(value) else None


def _float_or_nan(value):
    return float(value) if value is not None else math.nan


def _power(base, exponent):
    try:
        result = float(base) ** float(exponent)
    except (OverflowError, ValueError):
        return math.nan
    return result if math.isfinite(result) else math.nan


def calculate_item_stats(database_path=DATABASE_PATH):
    """Recreate the variant-stat rows from the normalized SQLite tables."""
    if not Path(database_path).is_file():
        raise FileNotFoundError(f"Database not found: {database_path}")

    with sqlite3.connect(database_path) as connection:
        connection.row_factory = sqlite3.Row
        weights = {
            row["parameter"]: float(row["value"])
            for row in connection.execute("SELECT parameter, value FROM Weights")
        }
        qualities = connection.execute(
            """
            SELECT qualityId, name, durabilityFactor, defenceFactor, massFactor
            FROM Quality ORDER BY qualityId
            """
        ).fetchall()
        thicknesses = connection.execute(
            """
            SELECT mt.materialId, mt.thicknessId, mt.arealDensityKgM2,
                   mt.thicknessFactor, t.name AS thickness_name
            FROM MaterialThickness AS mt
            JOIN Thickness AS t ON t.thicknessId = mt.thicknessId
            ORDER BY mt.materialId, mt.thicknessId
            """
        ).fetchall()
        material_colours = connection.execute(
            """
            SELECT mc.materialId, mc.colourId, c.name AS colour_name
            FROM MaterialColour AS mc
            JOIN Colour AS c ON c.colourId = mc.colourId
            ORDER BY mc.materialId, mc.colourId
            """
        ).fetchall()
        items = connection.execute(
            """
            SELECT i.itemId, i.name, i.areaM2, i.tierId, i.materialId,
                   p.name AS parent_name, m.pricePerKg, m.labourPerM2,
                   m.baseDurability, m.defStab, m.defSlash, m.defBludgeon,
                   m.priceQualityStep, m.refAreaM2,
                   d.durabilityFactor, d.defenceFactor, d.massFactor, d.priceFactor
            FROM Item AS i
            JOIN Material AS m ON m.materialId = i.materialId
            LEFT JOIN DesignTier AS d ON d.tierId = i.tierId
            LEFT JOIN ParentItem AS p ON p.parentItemId = i.parentItemId
            ORDER BY i.itemId
            """
        ).fetchall()
        material_thicknesses = {}
        for thickness in thicknesses:
            material_thicknesses.setdefault(thickness["materialId"], []).append(
                thickness
            )
        material_colour_rows = {}
        for colour in material_colours:
            material_colour_rows.setdefault(colour["materialId"], []).append(colour)

    rows = []
    for item in items:
        numeric_fields = (
            "areaM2",
            "pricePerKg",
            "labourPerM2",
            "baseDurability",
            "defStab",
            "defSlash",
            "defBludgeon",
            "priceQualityStep",
            "refAreaM2",
            "durabilityFactor",
            "defenceFactor",
            "massFactor",
            "priceFactor",
        )
        item_values = {
            field: _float_or_nan(item[field]) for field in numeric_fields
        }
        for colour in material_colour_rows.get(item["materialId"], []):
            for thickness in material_thicknesses.get(item["materialId"], []):
                for quality in qualities:
                    mass = (
                        _power(item_values["areaM2"], weights["m_area"])
                        * _power(thickness["arealDensityKgM2"], weights["m_density"])
                        * _power(quality["massFactor"], weights["m_quality"])
                        * _power(item_values["massFactor"], weights["m_tier"])
                    )
                    price = (
                        (
                            weights["pr_mat"] * mass * item_values["pricePerKg"]
                            + weights["pr_lab"]
                            * item_values["areaM2"]
                            * item_values["labourPerM2"]
                            * _power(
                                thickness["thicknessFactor"],
                                weights["pr_lab_thk"],
                            )
                        )
                        * _power(
                            item_values["priceQualityStep"],
                            (quality["qualityId"] - 4)
                            * weights["pr_quality"],
                        )
                        * _power(item_values["priceFactor"], weights["pr_tier"])
                    )
                    durability = (
                        item_values["baseDurability"]
                        * _power(thickness["thicknessFactor"], weights["du_thk"])
                        * _power(
                            quality["durabilityFactor"],
                            weights["du_quality"],
                        )
                        * _power(
                            item_values["durabilityFactor"],
                            weights["du_tier"],
                        )
                        * _power(
                            item_values["areaM2"] / item_values["refAreaM2"],
                            weights["du_area"],
                        )
                    )
                    defence_factor = (
                        _power(quality["defenceFactor"], weights["de_quality"])
                        * _power(
                            item_values["defenceFactor"],
                            weights["de_tier"],
                        )
                        * _power(
                            item_values["areaM2"] / item_values["refAreaM2"],
                            weights["de_area"],
                        )
                    )
                    defence = {}
                    for column, base_value, weight_name in (
                        ("stabDef", item_values["defStab"], "de_thk_stab"),
                        ("slashDef", item_values["defSlash"], "de_thk_slash"),
                        (
                            "bludgeonDef",
                            item_values["defBludgeon"],
                            "de_thk_blud",
                        ),
                    ):
                        defence[column] = (
                            base_value
                            * _power(
                                thickness["thicknessFactor"],
                                weights[weight_name],
                            )
                            * defence_factor
                        )

                    rows.append(
                        {
                            "itemUid": (
                                f"{item['name']}{item['parent_name'] or ''}"
                                f"{quality['name']}{thickness['thickness_name']}"
                                f"{colour['colour_name']}"
                            ).replace(" ", ""),
                            "itemId": item["itemId"],
                            "thicknessId": thickness["thicknessId"],
                            "qualityId": quality["qualityId"],
                            "colourId": colour["colourId"],
                            "price": _finite_or_none(price),
                            "durability": _finite_or_none(durability),
                            "massKg": _finite_or_none(mass),
                            **{
                                column: _finite_or_none(value)
                                for column, value in defence.items()
                            },
                        }
                    )

    rows.sort(
        key=lambda row: (
            row["itemId"],
            row["thicknessId"],
            row["qualityId"],
            row["colourId"],
        )
    )
    return rows


def recreate_stats_table(
    database_path=DATABASE_PATH,
    parquet_path=STATS_PATH,
    cache_path=PACKAGED_STATS_PATH,
):
    """Refresh the source Parquet and portable compressed stats cache."""
    rows = calculate_item_stats(database_path)
    columns = list(ITEM_STATS_COLUMNS)
    cache_path = Path(cache_path)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=cache_path.parent,
        suffix=".tmp",
        delete=False,
    ) as temporary_cache:
        temporary_cache_path = Path(temporary_cache.name)
    try:
        with gzip.open(
            temporary_cache_path,
            "wt",
            encoding="utf-8",
            compresslevel=9,
        ) as cache_file:
            json.dump(
                {
                    "version": PACKAGED_STATS_VERSION,
                    "columns": columns,
                    "rows": rows,
                },
                cache_file,
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            )

        if not IS_FROZEN:
            import pyarrow as pa
            import pyarrow.parquet as parquet

            schema = pa.schema(
                [
                    ("itemUid", pa.string()),
                    ("itemId", pa.int64()),
                    ("thicknessId", pa.int64()),
                    ("qualityId", pa.int64()),
                    ("colourId", pa.int64()),
                    *[(column, pa.float64()) for column in STAT_COLUMNS],
                ]
            )
            table = pa.Table.from_pylist(rows, schema=schema)
            parquet_path = Path(parquet_path)
            parquet_path.parent.mkdir(parents=True, exist_ok=True)
            parquet_temp = parquet_path.with_suffix(
                parquet_path.suffix + ".tmp"
            )
            parquet.write_table(table, parquet_temp)
            parquet_temp.replace(parquet_path)

        temporary_cache_path.replace(cache_path)
    except Exception:
        temporary_cache_path.unlink(missing_ok=True)
        raise

    return len(rows)
