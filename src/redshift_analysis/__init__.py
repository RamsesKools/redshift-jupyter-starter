"""Query and analyse a Redshift cluster from a notebook.

Two routes, same shape of result (a pandas DataFrame):

    from redshift_analysis import run_sql            # Data API, async, no direct network access needed
    from redshift_analysis import direct             # blocking socket, needs direct network access to the cluster

`run_sql` is re-exported from `data_api` because it is what almost every cell wants.
"""

from . import direct
from .data_api import (
    cancel_statement,
    describe_statement,
    fetch_statement_results,
    poll_statement,
    run_sql,
    run_sql_file,
    submit_sql,
    submit_sql_file,
)
from .project import find_project_root, load_project_env

__all__ = [
    "cancel_statement",
    "describe_statement",
    "direct",
    "fetch_statement_results",
    "find_project_root",
    "load_project_env",
    "poll_statement",
    "run_sql",
    "run_sql_file",
    "submit_sql",
    "submit_sql_file",
]
