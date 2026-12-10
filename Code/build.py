import gzip
import json
import math
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from Code.inventory_data import (
    PACKAGED_STATS_PATH,
    PACKAGED_STATS_VERSION,
    STAT_COLUMNS,
)
from Code.icon_mapping import write_icon_name_map

ROOT_DIRECTORY = Path(__file__).resolve().parent.parent
APP_NAME = "KCD3Wardrobe"
DATA_DIRECTORIES = ("outfits",)
DATABASE_FILENAME = "KCD3item.db"
PARQUET_FILENAME = "itemUID.parquet"
PACKAGED_COLUMNS = (
    "itemUid",
    "itemId",
    "qualityId",
    "thicknessId",
    "colourId",
    *STAT_COLUMNS,
)


def create_packaged_stats_cache(source_path, cache_path):
    import pyarrow.parquet as parquet

    table = parquet.read_table(source_path)
    missing_columns = set(PACKAGED_COLUMNS).difference(table.column_names)
    if missing_columns:
        raise ValueError(
            "Item stats parquet is missing columns: "
            + ", ".join(sorted(missing_columns))
        )

    rows = table.select(PACKAGED_COLUMNS).to_pylist()
    for row in rows:
        row["itemUid"] = str(row["itemUid"])
        for column in ("itemId", "qualityId", "thicknessId", "colourId"):
            row[column] = int(row[column])
        for column in STAT_COLUMNS:
            value = row[column]
            row[column] = (
                float(value)
                if value is not None and math.isfinite(float(value))
                else None
            )

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(
        cache_path,
        "wt",
        encoding="utf-8",
        compresslevel=9,
    ) as cache_file:
        json.dump(
            {
                "version": PACKAGED_STATS_VERSION,
                "columns": PACKAGED_COLUMNS,
                "rows": rows,
            },
            cache_file,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        )


def copy_icon_subfolders(source_directory, destination_directory):
    part_folders = [
        path
        for path in source_directory.iterdir()
        if path.is_dir() and path.name not in ("by_id", "custom")
    ]
    item_folders = [
        item_folder
        for part_folder in part_folders
        for item_folder in part_folder.iterdir()
        if item_folder.is_dir()
    ]
    if not item_folders:
        raise FileNotFoundError(
            f"No organized icon subfolders were found: {source_directory}"
        )

    for part_folder in part_folders:
        selected_items = [
            item_folder
            for item_folder in item_folders
            if item_folder.parent == part_folder
        ]
        if not selected_items:
            continue
        target_part = destination_directory / part_folder.name
        target_part.mkdir(parents=True, exist_ok=True)
        for item_folder in selected_items:
            shutil.copytree(
                item_folder,
                target_part / item_folder.name,
                dirs_exist_ok=True,
            )
    custom_icon_directory = source_directory / "custom"
    if custom_icon_directory.is_dir():
        shutil.copytree(
            custom_icon_directory,
            destination_directory / "custom",
            dirs_exist_ok=True,
        )
    database_icon_directory = source_directory / "by_id"
    if database_icon_directory.is_dir():
        shutil.copytree(
            database_icon_directory,
            destination_directory / "by_id",
            dirs_exist_ok=True,
        )


def main():
    host_platform = platform.system()
    if host_platform == "Windows":
        platform_name = "windows"
        archive_format = "zip"
        windowed_option = ["--windowed"]
    elif host_platform == "Linux":
        platform_name = "linux"
        archive_format = "gztar"
        windowed_option = []
    else:
        raise SystemExit(
            f"Unsupported build platform: {host_platform}. Build on Windows or Linux."
        )

    distribution_directory = ROOT_DIRECTORY / "dist"
    package_directory = distribution_directory / APP_NAME
    work_directory = ROOT_DIRECTORY / "build" / "pyinstaller"
    spec_directory = ROOT_DIRECTORY / "build" / "spec"
    for directory in (
        distribution_directory,
        work_directory,
        spec_directory,
    ):
        directory.mkdir(parents=True, exist_ok=True)

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        *windowed_option,
        "--name",
        APP_NAME,
        "--distpath",
        str(distribution_directory),
        "--workpath",
        str(work_directory),
        "--specpath",
        str(spec_directory),
        "--paths",
        str(ROOT_DIRECTORY),
        "--hidden-import",
        "PIL.WebPImagePlugin",
        "--exclude-module",
        "pandas",
        "--exclude-module",
        "pyarrow",
        "--exclude-module",
        "numpy",
        str(ROOT_DIRECTORY / "KCD3Game.py"),
    ]
    subprocess.run(command, cwd=ROOT_DIRECTORY, check=True)

    if not package_directory.is_dir():
        raise FileNotFoundError(
            f"PyInstaller did not create the expected folder: {package_directory}"
        )

    executable_name = f"{APP_NAME}.exe" if platform_name == "windows" else APP_NAME
    executable_path = package_directory / executable_name
    if not executable_path.is_file():
        raise FileNotFoundError(
            f"PyInstaller did not create the expected executable: {executable_path}"
        )
    with executable_path.open("rb") as executable:
        signature = executable.read(4)
    if platform_name == "windows" and signature[:2] != b"MZ":
        raise RuntimeError(f"Not a Windows executable: {executable_path}")
    if platform_name == "linux" and signature != b"\x7fELF":
        raise RuntimeError(f"Not a Linux executable: {executable_path}")
    if platform_name == "windows" and list(package_directory.rglob("*.so*")):
        raise RuntimeError(
            f"Linux shared libraries were found in the Windows build: "
            f"{package_directory}"
        )

    database_directory = ROOT_DIRECTORY / "db"
    package_database_directory = package_directory / "db"
    package_database_directory.mkdir(parents=True, exist_ok=True)
    database_path = database_directory / DATABASE_FILENAME
    if not database_path.is_file():
        raise FileNotFoundError(
            f"Required database file was not found: {database_path}"
        )
    shutil.copy2(database_path, package_database_directory / DATABASE_FILENAME)

    parquet_path = database_directory / PARQUET_FILENAME
    if not parquet_path.is_file():
        raise FileNotFoundError(f"Item stats parquet not found: {parquet_path}")
    create_packaged_stats_cache(
        parquet_path,
        package_database_directory / PACKAGED_STATS_PATH.name,
    )

    copy_icon_subfolders(ROOT_DIRECTORY / "icons", package_directory / "icons")
    mapping_source = ROOT_DIRECTORY / "icons" / "iconid2.csv"
    if not mapping_source.is_file():
        mapping_source = ROOT_DIRECTORY / "icons" / "iconid.csv"
    write_icon_name_map(
        mapping_source,
        package_directory / "icons" / "icon_name_map.json",
    )
    icon_overrides_path = ROOT_DIRECTORY / "icons" / "icon_overrides.json"
    if icon_overrides_path.is_file():
        shutil.copy2(
            icon_overrides_path,
            package_directory / "icons" / icon_overrides_path.name,
        )
    for folder_name in DATA_DIRECTORIES:
        source_directory = ROOT_DIRECTORY / folder_name
        if not source_directory.is_dir():
            raise FileNotFoundError(
                f"Required distribution folder was not found: {source_directory}"
            )
        shutil.copytree(
            source_directory,
            package_directory / folder_name,
            dirs_exist_ok=True,
        )

    archive_path = shutil.make_archive(
        str(distribution_directory / f"{APP_NAME}-{platform_name}"),
        archive_format,
        root_dir=distribution_directory,
        base_dir=APP_NAME,
    )
    print(f"Build folder: {package_directory}")
    print(f"Distributable archive: {archive_path}")


if __name__ == "__main__":
    main()
