"""Central configuration for the PenguEats application."""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
DATABASE_PATH = DATA_DIR / "pengueats.db"

CURRENCY_CODE = "ZMW"
CURRENCY_NAME = "Zambian Kwacha"
MINOR_UNIT_NAME = "ngwee"
MINOR_UNITS_PER_MAJOR = 100
NEAR_EXPIRY_DAYS = 2
TIMEZONE = "Africa/Lusaka"

DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)


class FlaskConfig:
    """Flask settings that keep the web app anchored to the project data file."""

    SECRET_KEY = ""
    DATABASE_PATH = str(DATABASE_PATH)
    JSON_SORT_KEYS = False
