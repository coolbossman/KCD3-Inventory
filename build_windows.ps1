$ErrorActionPreference = "Stop"

$RootDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $RootDirectory

foreach ($Module in @("PIL", "pandas", "pyarrow", "PyInstaller")) {
    & python -c "import importlib.util, sys; sys.exit(0 if importlib.util.find_spec('$Module') else 1)"
    if ($LASTEXITCODE -ne 0) {
        throw "Missing Python module '$Module'. Run: python -m pip install -r requirements-build.txt"
    }
}

$BuildDirectory = Join-Path $RootDirectory "build"
$DistributionDirectory = Join-Path $RootDirectory "dist"
$PackageDirectory = Join-Path $DistributionDirectory "KCD3Wardrobe"
$WorkDirectory = Join-Path $BuildDirectory "pyinstaller"
$SpecDirectory = Join-Path $BuildDirectory "spec"

New-Item -ItemType Directory -Path $WorkDirectory, $SpecDirectory -Force | Out-Null

& python -m PyInstaller `
    --noconfirm `
    --clean `
    --onedir `
    --windowed `
    --name KCD3Wardrobe `
    --distpath $DistributionDirectory `
    --workpath $WorkDirectory `
    --specpath $SpecDirectory `
    --collect-all pandas `
    --collect-all pyarrow `
    KCD3Game.py

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed to build KCD3Wardrobe."
}

foreach ($Folder in @("db", "icons", "outfits")) {
    $SourceDirectory = Join-Path $RootDirectory $Folder
    if (-not (Test-Path -LiteralPath $SourceDirectory -PathType Container)) {
        throw "Required distribution folder was not found: $SourceDirectory"
    }

    $DestinationDirectory = Join-Path $PackageDirectory $Folder
    New-Item -ItemType Directory -Path $DestinationDirectory -Force | Out-Null
    Get-ChildItem -LiteralPath $SourceDirectory -Force | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination $DestinationDirectory -Recurse -Force
    }
}

Write-Host "Build complete: $PackageDirectory"
Write-Host "Distribute the complete folder, not only KCD3Wardrobe.exe."
