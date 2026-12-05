import gzip
import json
import math
import sqlite3
from pathlib import Path

from app_paths import APP_DIRECTORY, IS_FROZEN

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


def load_item_stats(parquet_path=STATS_PATH, database_path=DATABASE_PATH):
    required_columns = (
        "itemUid",
        "itemId",
        "qualityId",
        "thicknessId",
        "colourId",
        *STAT_COLUMNS,
    )
    required_column_set = set(required_columns)

    if IS_FROZEN:
        if not PACKAGED_STATS_PATH.is_file():
            raise FileNotFoundError(
                f"Packaged item stats cache not found: {PACKAGED_STATS_PATH}"
            )
        with gzip.open(PACKAGED_STATS_PATH, "rt", encoding="utf-8") as stats_file:
            cache = json.load(stats_file)
        if (
            not isinstance(cache, dict)
            or cache.get("version") != PACKAGED_STATS_VERSION
            or not isinstance(cache.get("columns"), list)
            or not isinstance(cache.get("rows"), list)
        ):
            raise ValueError("The packaged item stats cache has an invalid format.")
        missing_columns = required_column_set.difference(cache["columns"])
        rows = cache["rows"]
    else:
        parquet_path = Path(parquet_path)
        if not parquet_path.is_file():
            raise FileNotFoundError(f"Item stats parquet not found: {parquet_path}")
        import pyarrow.parquet as parquet

        table = parquet.read_table(parquet_path)
        missing_columns = required_column_set.difference(table.column_names)
        rows = table.select(required_columns).to_pylist()

    if missing_columns:
        raise ValueError(
            "Item stats data is missing columns: "
            + ", ".join(sorted(missing_columns))
        )

    if not Path(database_path).is_file():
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
