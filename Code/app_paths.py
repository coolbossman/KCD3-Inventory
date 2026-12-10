import sys
from pathlib import Path


IS_FROZEN = bool(getattr(sys, "frozen", False))
APP_DIRECTORY = (
    Path(sys.executable).resolve().parent
    if IS_FROZEN
    else Path(__file__).resolve().parent.parent
)
