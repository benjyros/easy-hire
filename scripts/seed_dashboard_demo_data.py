"""Manage local SQLite demo data for EasyHire.

The app now seeds this demo data automatically on first startup when the local
database is empty. This script remains useful when you want to reseed or clear
the demo dataset manually during development.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from easyhire.db.seed import (  # noqa: E402
    DEMO_CANDIDATE_EMAIL,
    DEMO_HR_EMAIL,
    DEMO_PASSWORD,
    clear_demo_data,
    seed_demo_data,
)
from easyhire.db.session import create_db_and_tables, get_session  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--clear",
        action="store_true",
        help="remove the local EasyHire demo seed data",
    )
    args = parser.parse_args()

    create_db_and_tables()

    with get_session() as session:
        if args.clear:
            clear_demo_data(session)
            print("Removed EasyHire demo data.")
            return

        seed_demo_data(session)

    print("Seeded EasyHire demo data.")
    print(f"HR login: {DEMO_HR_EMAIL}")
    print(f"Candidate login: {DEMO_CANDIDATE_EMAIL}")
    print(f"Password: {DEMO_PASSWORD}")
    print("Open: http://127.0.0.1:8001/")


if __name__ == "__main__":
    main()
