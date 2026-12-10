import csv
import json
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


MAPPING_VERSION = 1
SPREADSHEET_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
DOCUMENT_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def normalize_item_name(name):
    return re.sub(r"[^a-z0-9]+", "", str(name).casefold())


def _column_index(cell_reference):
    letters = re.match(r"[A-Z]+", cell_reference)
    if letters is None:
        raise ValueError(f"Invalid spreadsheet cell reference: {cell_reference}")
    index = 0
    for letter in letters.group():
        index = index * 26 + ord(letter) - ord("A") + 1
    return index - 1


def _cell_value(cell, shared_strings):
    value = cell.find(f"{{{SPREADSHEET_NS}}}v")
    if cell.attrib.get("t") == "inlineStr":
        return "".join(
            text.text or ""
            for text in cell.iter(f"{{{SPREADSHEET_NS}}}t")
        ).strip()
    if value is None or value.text is None:
        return ""
    if cell.attrib.get("t") == "s":
        return shared_strings[int(value.text)].strip()
    return value.text.strip()


def load_icon_name_mappings(mapping_path):
    mapping_path = Path(mapping_path)
    raw_prefix = mapping_path.read_bytes()[:4]
    if mapping_path.suffix.casefold() == ".json":
        with mapping_path.open("r", encoding="utf-8") as map_file:
            data = json.load(map_file)
        if (
            not isinstance(data, dict)
            or data.get("version") != MAPPING_VERSION
            or not isinstance(data.get("items"), dict)
        ):
            raise ValueError(f"Invalid icon name map: {mapping_path}")
        return data["items"]
    if raw_prefix.startswith(b"PK"):
        rows = _read_spreadsheet(mapping_path)
    else:
        with mapping_path.open("r", encoding="utf-8-sig", newline="") as mapping_file:
            rows = list(csv.DictReader(mapping_file))

    if not rows:
        return {}
    headers = {str(key).strip().casefold(): key for key in rows[0]}
    icon_column = headers.get("iconid")
    if icon_column is None:
        raise ValueError(f"Icon mapping file has no IconId column: {mapping_path}")
    name_columns = [
        key
        for normalized, key in headers.items()
        if normalized == "realitemname" or normalized.startswith("secondrealitemname")
        or normalized.startswith("thirdrealitemname")
        or normalized.startswith("fourthrealitemname")
    ]
    if not name_columns:
        name_columns = [
            key
            for normalized, key in headers.items()
            if normalized != "iconid"
        ]

    mappings = {}
    for row in rows:
        icon_id = str(row.get(icon_column, "")).strip()
        if not icon_id:
            continue
        for column in name_columns:
            name = str(row.get(column, "") or "").strip()
            normalized_name = normalize_item_name(name)
            if normalized_name:
                mappings.setdefault(normalized_name, {}).setdefault(name, set()).add(
                    icon_id
                )
    return {
        normalized: {
            "name": min(names, key=str.casefold),
            "icon_ids": sorted(icon_ids, key=str.casefold),
        }
        for normalized, names in mappings.items()
        for icon_ids in [set().union(*names.values())]
    }


def load_icon_mapping_records(mapping_path):
    """Return each icon-to-name row, retaining its description."""
    mapping_path = Path(mapping_path)
    if mapping_path.suffix.casefold() == ".json":
        mappings = load_icon_name_mappings(mapping_path)
        return [
            {"icon_id": icon_id, "name": item["name"], "description": ""}
            for item in mappings.values()
            for icon_id in item["icon_ids"]
        ]
    if mapping_path.read_bytes()[:2] == b"PK":
        rows = _read_spreadsheet(mapping_path)
    else:
        with mapping_path.open("r", encoding="utf-8-sig", newline="") as mapping_file:
            rows = list(csv.DictReader(mapping_file))

    if not rows:
        return []
    headers = {str(key).strip().casefold(): key for key in rows[0]}
    icon_column = headers.get("iconid")
    if icon_column is None:
        raise ValueError(f"Icon mapping file has no IconId column: {mapping_path}")
    name_columns = [
        key
        for normalized, key in headers.items()
        if normalized == "realitemname"
        or normalized.startswith("secondrealitemname")
        or normalized.startswith("thirdrealitemname")
        or normalized.startswith("fourthrealitemname")
    ]
    description_column = headers.get("description")

    records = []
    for row in rows:
        icon_id = str(row.get(icon_column, "") or "").strip()
        if not icon_id:
            continue
        for column in name_columns:
            name = str(row.get(column, "") or "").strip()
            if not name:
                continue
            records.append(
                {
                    "icon_id": icon_id,
                    "name": name,
                    "description": (
                        str(row.get(description_column, "") or "").strip()
                        if description_column is not None
                        else ""
                    ),
                }
            )
    return records


def _read_spreadsheet(mapping_path):
    with zipfile.ZipFile(mapping_path) as workbook:
        shared_strings = []
        if "xl/sharedStrings.xml" in workbook.namelist():
            shared_root = ET.fromstring(workbook.read("xl/sharedStrings.xml"))
            shared_strings = [
                "".join(
                    text.text or ""
                    for text in entry.iter(f"{{{SPREADSHEET_NS}}}t")
                )
                for entry in shared_root.findall(f"{{{SPREADSHEET_NS}}}si")
            ]

        workbook_root = ET.fromstring(workbook.read("xl/workbook.xml"))
        relationships_root = ET.fromstring(
            workbook.read("xl/_rels/workbook.xml.rels")
        )
        relationships = {
            relationship.attrib["Id"]: relationship.attrib["Target"]
            for relationship in relationships_root.findall(
                f"{{{PACKAGE_REL_NS}}}Relationship"
            )
        }
        sheet = workbook_root.find(
            f"{{{SPREADSHEET_NS}}}sheets/{{{SPREADSHEET_NS}}}sheet"
        )
        if sheet is None:
            raise ValueError(f"No worksheet found in {mapping_path}")
        target = relationships[sheet.attrib[f"{{{DOCUMENT_REL_NS}}}id"]]
        worksheet_path = (
            target.lstrip("/")
            if target.startswith("/")
            else posixpath.normpath(posixpath.join("xl", target))
        )
        worksheet_root = ET.fromstring(workbook.read(worksheet_path))
        worksheet_rows = worksheet_root.findall(
            f".//{{{SPREADSHEET_NS}}}sheetData/{{{SPREADSHEET_NS}}}row"
        )

    if not worksheet_rows:
        return []
    raw_rows = []
    for row in worksheet_rows:
        values = {}
        for cell in row.findall(f"{{{SPREADSHEET_NS}}}c"):
            values[_column_index(cell.attrib["r"])] = _cell_value(
                cell,
                shared_strings,
            )
        raw_rows.append(values)

    headers = raw_rows[0]
    output = []
    for row in raw_rows[1:]:
        output.append(
            {
                headers[index]: row.get(index, "")
                for index in headers
                if headers[index]
            }
        )
    return output


def write_icon_name_map(mapping_path, output_path):
    mappings = load_icon_name_mappings(mapping_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as map_file:
        json.dump(
            {"version": MAPPING_VERSION, "items": mappings},
            map_file,
            ensure_ascii=False,
            separators=(",", ":"),
        )
