"""Redshift Data API helpers: submit SQL, poll it, fetch the result as a DataFrame.

This is the default route. It needs no direct network access to the cluster, and because it is asynchronous a query
that outlives its notebook cell is still reachable by statement id.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import boto3
import pandas as pd

TERMINAL_STATUSES = {"ABORTED", "FAILED", "FINISHED"}
VALID_TARGETS = {"ACC", "PRD"}


def _client():
    return boto3.client("redshift-data", region_name=os.getenv("AWS_REGION"))


def _resolve_target(target: str | None = None) -> str:
    selected = (
        target or os.getenv("REDSHIFT_DATA_API_TARGET", os.getenv("DB_TARGET", "ACC"))
    ).upper()
    if selected not in VALID_TARGETS:
        raise ValueError(
            "Set target, REDSHIFT_DATA_API_TARGET or DB_TARGET to one of: "
            f"{', '.join(sorted(VALID_TARGETS))}."
        )
    return selected


def _target_arguments(target: str | None = None) -> dict[str, str]:
    """Build the endpoint/auth kwargs for one target from REDSHIFT_DATA_API_<TARGET>_*.

    Config is read per target rather than from a single flat set of variables, so a
    kernel that has been reused all afternoon cannot silently point at the wrong
    environment.
    """
    selected = _resolve_target(target)
    prefix = f"REDSHIFT_DATA_API_{selected}_"

    cluster_identifier = os.getenv(f"{prefix}CLUSTER_IDENTIFIER")
    workgroup_name = os.getenv(f"{prefix}WORKGROUP_NAME")
    if bool(cluster_identifier) == bool(workgroup_name):
        raise ValueError(
            f"Set exactly one of {prefix}CLUSTER_IDENTIFIER or {prefix}WORKGROUP_NAME."
        )

    database = os.getenv(f"{prefix}DATABASE")
    if not database:
        raise ValueError(f"Set {prefix}DATABASE.")

    arguments: dict[str, str] = {"Database": database}
    if cluster_identifier:
        arguments["ClusterIdentifier"] = cluster_identifier
    else:
        arguments["WorkgroupName"] = workgroup_name

    # With a secret ARN, Redshift fetches the credentials itself and the notebook
    # never handles a password.
    secret_arn = os.getenv(f"{prefix}SECRET_ARN")
    db_user = os.getenv(f"{prefix}DB_USER")
    if secret_arn:
        arguments["SecretArn"] = secret_arn
    elif db_user:
        arguments["DbUser"] = db_user

    return arguments


def submit_sql(
    sql: str,
    statement_name: str | None = None,
    target: str | None = None,
) -> str:
    """Submit SQL and return its statement id without waiting for completion."""
    response = _client().execute_statement(
        Sql=sql,
        StatementName=statement_name or "analysis",
        **_target_arguments(target),
    )
    return response["Id"]


def submit_sql_file(
    path: Path | str,
    target: str | None = None,
    **params: Any,
) -> str:
    """Load a .sql file, format any {placeholders} in it, and submit it.

    Placeholders are filled with str.format, so the SQL file stays runnable on its
    own in a SQL client as long as it has no placeholders.
    """
    path = Path(path)
    sql = path.read_text()
    if params:
        sql = sql.format(**params)
    return submit_sql(sql, statement_name=path.stem, target=target)


def describe_statement(statement_id: str) -> dict[str, Any]:
    """Return execution metadata for a statement, including any Redshift error."""
    return _client().describe_statement(Id=statement_id)


def poll_statement(
    statement_id: str,
    poll_interval_seconds: int = 5,
    max_wait_seconds: int | None = None,
) -> dict[str, Any]:
    """Block until the statement finishes, fails, is aborted, or the wait runs out."""
    started_at = time.monotonic()
    while True:
        details = describe_statement(statement_id)
        if details["Status"] in TERMINAL_STATUSES:
            return details
        if max_wait_seconds is not None and time.monotonic() - started_at >= max_wait_seconds:
            return details
        time.sleep(poll_interval_seconds)


def cancel_statement(statement_id: str) -> str:
    """Request cancellation of a running statement."""
    return _client().cancel_statement(Id=statement_id)["Status"]


def _field_value(field: dict[str, Any]) -> Any:
    if field.get("isNull"):
        return None
    for key in ("stringValue", "longValue", "doubleValue", "booleanValue", "blobValue"):
        if key in field:
            return field[key]
    return None


def fetch_statement_results(statement_id: str) -> pd.DataFrame:
    """Fetch every page of a finished statement's result set into a DataFrame."""
    client = _client()
    pages: list[dict[str, Any]] = []
    next_token: str | None = None
    while True:
        arguments: dict[str, str] = {"Id": statement_id}
        if next_token:
            arguments["NextToken"] = next_token
        response = client.get_statement_result(**arguments)
        pages.append(response)
        next_token = response.get("NextToken")
        if not next_token:
            break

    columns = [metadata["name"] for metadata in pages[0].get("ColumnMetadata", [])]
    rows = [
        [_field_value(field) for field in record]
        for page in pages
        for record in page.get("Records", [])
    ]
    return pd.DataFrame(rows, columns=columns)


def run_sql(
    sql: str,
    name: str = "analysis",
    target: str | None = None,
    poll_interval_seconds: int = 5,
) -> pd.DataFrame:
    """Submit SQL, wait for it, and return the result set. The everyday entry point.

    Raises with the Redshift error message attached, because a bare "FAILED" in a
    notebook output tells you nothing about what to fix.
    """
    statement_id = submit_sql(sql, statement_name=name, target=target)
    details = poll_statement(statement_id, poll_interval_seconds=poll_interval_seconds)
    if details["Status"] != "FINISHED":
        raise RuntimeError(
            f"{details['Status']} ({statement_id}): "
            f"{details.get('Error', 'no error message')}"
        )
    if not details.get("HasResultSet"):
        return pd.DataFrame()
    return fetch_statement_results(statement_id)


def run_sql_file(
    path: Path | str,
    target: str | None = None,
    poll_interval_seconds: int = 5,
    **params: Any,
) -> pd.DataFrame:
    """Load a .sql file, submit it, wait, and return the result set."""
    path = Path(path)
    sql = path.read_text()
    if params:
        sql = sql.format(**params)
    return run_sql(
        sql,
        name=path.stem,
        target=target,
        poll_interval_seconds=poll_interval_seconds,
    )
