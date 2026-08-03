---
name: redshift-jupyter-analysis
description: Query and analyse Redshift data from local Jupyter notebooks, using the Redshift Data API or a direct connection. Use when the user wants to run SQL against the cluster from a notebook, investigate or compare data, submit a long-running query, build an analysis notebook, or when a cell fails with expired AWS credentials, a Data API error, or a Redshift SQL error. Covers the notebook editing channel, ACC/PRD target selection, and Redshift SQL pitfalls.
license: MIT
---

# Redshift analysis in local Jupyter

This repo is a `uv` project.
`uv sync` creates `.venv` and installs the `redshift_analysis` package into it, so notebooks import it directly with no `sys.path` juggling.
See [README.md](../../../README.md) for setup; this skill covers how to *work* in here.

## Edit notebooks with the editor's notebook tools, not the Jupyter MCP

Use the native notebook tools of whatever editor you are in (in VS Code: `copilot_getNotebookSummary`, `edit_notebook_file`, `run_notebook_cell`, `read_notebook_cell_output`, `restart_notebook_kernel`, `configure_python_notebook`).

1. **Read the notebook summary before every edit.** Cell ids change as the notebook is modified; acting on a stale id edits the wrong cell.
2. **Never touch the raw `.ipynb` JSON** - not to read it, not to modify it.
   It bypasses the editor's document model and leaves stale outputs and noisy metadata behind.
3. **Do not mix in a Jupyter MCP server.** The MCP server and the editor keep separate copies of the document; when they diverge the MCP write wins and silently destroys cells.
4. Refer to cells by **number** when talking to the user.
   Cell ids are not visible to them.

## Starting a new analysis notebook

In this order, before any analysis query:

1. **Check the AWS session is alive** - one cheap call, `aws sts get-caller-identity` or a `select current_database()` through the Data API.
   Finding out an hour later that the token was already dead wastes the whole run.
2. **Create the notebook** under `notebooks/`, and attach the `.venv` kernel.
   Do not create a new environment and do not call bare `python`/`python3` - `uv sync` and `uv run` manage this project.
3. **Cell 1 is markdown**: what is being compared or measured, and the parameter table.
   The rest of the notebook is a function of it.
4. **Cell 2 is the setup cell** and nothing else belongs in it.
   Copy it from `notebooks/00-getting-started.ipynb` rather than retyping - the helper signatures and the column names they return are already known to be right.

   Put **every** schema name, table name, date window and column list in it as a constant.
   A kernel restart then costs one cell, not an afternoon.
5. **Check whether scratch tables already exist** before materialising anything.
   A previous run often left usable ones.
   Confirm ownership, `SELECT` privilege, row count and partition range first, and only rebuild if they are genuinely stale.

## Two query routes

| | Data API | direct connection |
| --- | --- | --- |
| module | `redshift_analysis.data_api` | `redshift_analysis.direct` |
| network access | **not needed** | **direct network access to the cluster required** |
| blocking | async: submit, poll, fetch | blocking socket |
| use for | anything slow, and by default | quick interactive lookups |

**Prefer the Data API.** No network access required, and it survives a long query without holding a notebook socket open.

```python
from redshift_analysis import run_sql
df = run_sql(sql, name="descriptive-name", target="ACC")     # blocking wrapper

from redshift_analysis import submit_sql, describe_statement, fetch_statement_results
statement_id = submit_sql(sql, statement_name="...", target="ACC")   # async
```

The statement id is just a string - keep it in a variable and a query that outlives its cell can still be polled, fetched or cancelled.
On failure `describe_statement` carries the Redshift error message; `run_sql` already raises with it attached.

Also available: `run_sql_file(path, target=..., **placeholders)`, `submit_sql_file`, `poll_statement`, `cancel_statement`.

## Targets and credentials

Select the environment per statement with `target="ACC"` or `target="PRD"`, or by `REDSHIFT_DATA_API_TARGET` in `.env` (falls back to `DB_TARGET`).
Config is read from target-prefixed `REDSHIFT_DATA_API_<TARGET>_*` variables, so a reused kernel cannot silently connect to the wrong environment.

**Default to ACC.** Only use PRD when the user asks, and say which one you used when reporting numbers.

Both targets authenticate through `REDSHIFT_DATA_API_<TARGET>_SECRET_ARN`.
Redshift fetches the credentials from Secrets Manager itself, so the notebook never handles the password.
Never print secret values into a cell output.

### When the SSO token expires, stop and ask the user to re-log in

SSO sessions expire on a timer, so a long analysis will usually outlive one.
Symptoms:

- `ExpiredTokenException: The security token included in the request is expired`
- `NoCredentials: Unable to locate credentials` from the AWS CLI
- `LoginRefreshRequired`

**You cannot fix this yourself.** `aws login` opens a browser for the SSO flow and needs the user at the keyboard; running it from an agent terminal hangs on a prompt nobody can answer.
Do not try, and do not work around it by switching profiles or regions.

1. **Tell the user the token expired and ask them to run `aws login`.** Say which query was interrupted.
2. Wait.
   Do not run further cells - every one will fail the same way and burn minutes on Data API timeouts.
3. Once they confirm, **restart the kernel.** boto3 caches its session at module level, so a kernel that was alive during the expiry keeps failing even after a successful re-login.
4. Re-run the setup cell, then the cell that failed.

Because step 3 destroys every in-memory DataFrame, **keep the notebook re-runnable end to end**: each cell derives what it needs from the setup cell's constants, never from a variable that only exists because an exploratory cell happened to run.
Expensive intermediates belong in scratch tables, not in kernel memory.

This is the single most common cause of "the query worked an hour ago and now it doesn't".

## Working practices

- **Materialise heavy intermediates.** Repeated full-range scans of external/Spectrum tables are slow enough to derail an analysis.
  `CREATE TABLE ... AS` into a scratch table once, then query that.
- **Keep small ad hoc SQL inline** in the cell it belongs to.
  Move large or reusable SQL into `sql/` and load it with `run_sql_file`.
- **Parameterise at the top**, so the whole notebook can be re-pointed in one edit.
- **Write findings as markdown cells as you go**, next to the output that supports them, with the actual numbers in.
  A notebook whose conclusions are only in chat is not evidence.
- **Report the actual output** back to the user, not a paraphrase of what you expected.
- One analysis per folder or notebook, named for the sprint or the incident.

## Charts

- Two measures on different scales get **two panels sharing an x-axis, never a second y-axis.**
  A dual-axis chart lets you place the crossover anywhere, so it shows whatever you want.
- One series needs no legend - the title names it.
  Two or more always get one.
- Keep grid and axes recessive.
  Format the tick labels (thousands separators, percentages); raw floats on an axis are a tell that nobody looked at the chart.
- Colours: `#2a78d6` then `#eb6834`, in that order.
  Both are colourblind-safe against each other and against a light background.

## Sanity checks before believing a result

- Check a join's output row count against its inputs.
  If the output exceeds either input, the grain is wrong and the join fanned out - de-duplicate to a real grain first.
- A surprisingly large difference is more often a broken query than broken data.
  Verify the query before writing the finding down.
- Confirm a filtered window actually contains data before concluding something is missing.
- The Data API returns everything as strings or longs.
  Cast explicitly before arithmetic, or a column you assumed was numeric will concatenate instead of adding up.

## Redshift SQL pitfalls

| symptom | cause and fix |
| --- | --- |
| `LISTAGG ... with other distinct aggregate function not supported` | `LISTAGG` cannot sit beside `count(distinct ...)`. De-duplicate in a preceding CTE, then aggregate. |
| syntax error near `rows` | `rows` is reserved. Rename the alias. |
| `Invalid digit, Value ''` | casting a `varchar` that holds empty strings. Test the cast first. |
| a nullable column compares unequal to itself | use `is distinct from`; `<>` silently drops NULL-vs-value pairs. |
| `count(distinct a, b)` rejected | not valid in Redshift. Group first, then count the groups. |

## Safety

- Treat the cluster as **read-only** apart from scratch tables you created for the analysis.
- Never `DROP` or `TRUNCATE` anything outside your own scratch objects without explicit confirmation.
- Do not echo secret values, connection strings or ARNs from `.env` into notebook output or chat.
  Committed notebook outputs are a real leak path.
