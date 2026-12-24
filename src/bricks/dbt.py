"""Run dbt with the database settings from DATABASE_URL.

Run with: uv run python -m bricks.dbt build
"""

import os
import subprocess
import sys
from pathlib import Path

from bricks.db import get_engine

PROJECT = Path(__file__).resolve().parents[2] / "dbt"


def main() -> int:
    url = get_engine().url
    env = os.environ | {
        "BRICKS_DB_HOST": url.host or "localhost",
        "BRICKS_DB_PORT": str(url.port or 5432),
        "BRICKS_DB_USER": url.username or "",
        "BRICKS_DB_PASSWORD": url.password or "",
        "BRICKS_DB_NAME": url.database or "",
        "DBT_PROFILES_DIR": str(PROJECT),
        "PYTHONUTF8": "1",  # dbt prints arrows that the Windows console encoding lacks
    }
    return subprocess.run(["dbt", *sys.argv[1:]], cwd=PROJECT, env=env).returncode


if __name__ == "__main__":
    sys.exit(main())
