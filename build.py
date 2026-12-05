import platform
import shutil
import subprocess
import sys
from pathlib import Path


ROOT_DIRECTORY = Path(__file__).resolve().parent
APP_NAME = "KCD3Wardrobe"
DATA_DIRECTORIES = ("icons", "outfits")
DATABASE_FILES = ("KCD3item.db", "itemUID.parquet")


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
        "--collect-all",
        "pandas",
        "--collect-all",
        "pyarrow",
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

    database_directory = ROOT_DIRECTORY / "db"
    package_database_directory = package_directory / "db"
    package_database_directory.mkdir(parents=True, exist_ok=True)
    for filename in DATABASE_FILES:
        source_file = database_directory / filename
        if not source_file.is_file():
            raise FileNotFoundError(
                f"Required database file was not found: {source_file}"
            )
        shutil.copy2(source_file, package_database_directory / filename)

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
