"""Direct socket connection to Redshift, for quick interactive lookups.

Blocking, and only reachable with direct network access to the cluster. Prefer `data_api` for anything that
might be slow. This route exists because a two-second lookup should not cost a
submit/poll/fetch round trip.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pandas as pd
import redshift_connector


def connect_db(timeout_seconds: int | None = None):
    """Open a connector session. Use as a context manager so the socket is closed."""
    return redshift_connector.connect(
        host=os.environ["DB_HOST"],
        port=int(os.getenv("DB_PORT", "5439")),
        database=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        ssl=True,
        sslmode=os.getenv("DB_SSLMODE", "require"),
        timeout=timeout_seconds or int(os.getenv("DB_CONNECT_TIMEOUT", "30")),
    )


def run_sql(
    sql: str,
    params: dict | None = None,
    timeout_seconds: int | None = None,
) -> pd.DataFrame:
    """Run one bounded query over a direct connection and return a DataFrame."""
    with connect_db(timeout_seconds=timeout_seconds) as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql, params or {})
            rows = cursor.fetchall()
            columns = [description[0] for description in cursor.description]
    return pd.DataFrame(rows, columns=columns)


def run_sql_file(
    path: Path | str,
    params: dict | None = None,
    timeout_seconds: int | None = None,
    **format_params: Any,
) -> pd.DataFrame:
    """Load a .sql file and run it over a direct connection."""
    sql = Path(path).read_text()
    if format_params:
        sql = sql.format(**format_params)
    return run_sql(sql, params=params, timeout_seconds=timeout_seconds)
