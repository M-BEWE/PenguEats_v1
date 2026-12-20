"""PenguEats application entry point."""

from database.db import DatabaseError
from database.init_db import initialise_database


def main() -> None:
    """Initialise the database and open the desktop application."""
    try:
        initialise_database()
        from ui.app import run_app

        run_app()
    except DatabaseError as exc:
        print(f"PenguEats could not start: {exc}")


if __name__ == "__main__":
    main()
