# Redshift + Jupyter starter

The minimum setup for querying a Redshift cluster from a local Jupyter notebook and analysing the result in pandas, with an AI coding agent doing most of the typing.

It is a template, not a framework.
Two small modules, two example notebooks, and a skill file that teaches an agent how to work in it.
Clone it, point it at a question, throw the notebooks away when you are done.

## Setup

New laptop, or no `uv` yet? See [SETUP.md](SETUP.md) for prerequisites, installing `uv`, and the AWS/IAM setup needed for the Data API and direct connection routes.

```bash
uv sync                      # creates .venv and installs the redshift_analysis package
cp .env.example .env         # then fill it in
```

Open `notebooks/00-getting-started.ipynb` and select the `.venv` kernel.
The first cell proves the connection works; if it does not, nothing else is worth debugging yet.

## What's here

```
src/redshift_analysis/    the helpers, installed into .venv by uv sync
  data_api.py             async Data API: submit -> poll -> fetch. The default route.
  direct.py               blocking socket via redshift_connector. Needs direct network access to the cluster.
  project.py              find the project root, load .env
sql/                      queries too long or too reusable to live in a cell
notebooks/
  00-getting-started.ipynb    connection, inline SQL, SQL files, pandas, charts, reporting
  01-table-comparison.ipynb   a real analysis end to end: is this pipeline a faithful replacement?
.agents/skills/           the skill that teaches an agent how to work in here
.github/prompts/          a reusable prompt file that kicks off a whole analysis
```

## Two routes to the cluster

| | Data API | direct connection |
| --- | --- | --- |
| module | `redshift_analysis.data_api` | `redshift_analysis.direct` |
| network access | not needed | **required** |
| blocking | async: submit, poll, fetch | blocking socket |
| use for | anything slow, and by default | quick interactive lookups |

Both return a `pandas.DataFrame`.
Default to the Data API: no direct network access to the cluster needed, and a long query does not hold a notebook socket open for twenty minutes.

```python
from redshift_analysis import run_sql

df = run_sql("select count(*) from analytics_scratch.order_status_update", target="ACC")
```

For something genuinely slow, submit it and come back - the statement id outlives the cell:

```python
from redshift_analysis import submit_sql, describe_statement, fetch_statement_results

statement_id = submit_sql(heavy_sql, statement_name="monthly-rollup", target="ACC")
...
describe_statement(statement_id)["Status"]      # FINISHED?
df = fetch_statement_results(statement_id)
```

## Targets

Every call takes `target="ACC"` or `target="PRD"`; without one it falls back to `REDSHIFT_DATA_API_TARGET` in `.env`.
Config is read from target-prefixed `REDSHIFT_DATA_API_<TARGET>_*` variables, so a kernel you have had open all afternoon cannot silently connect to the wrong environment.
That is the whole reason for the prefix.

**Default to ACC.** Only use PRD when someone asks for it, and say which one you used when you report numbers.

Only have one database? See [SETUP.md](SETUP.md#only-one-redshift-database) - set it up as ACC and skip PRD entirely.

Authentication goes through `REDSHIFT_DATA_API_<TARGET>_SECRET_ARN`.
Redshift fetches the credentials from Secrets Manager itself, so the notebook never handles a password.

## Working with an agent in here

`.agents/skills/redshift-jupyter-analysis/SKILL.md` is the file that matters.
It tells the agent which notebook editing channel to use, the setup-cell pattern, how to pick a target, what to do when the SSO token expires, and the Redshift SQL pitfalls that otherwise cost an afternoon each.
Point your agent at it before asking for an analysis.

`.github/prompts/table-validation.prompt.md` is the other half: a prompt file that kicks off a whole structured analysis, in order, without you re-explaining the method every time.

The habit that matters most: **make the agent write findings as markdown cells, next to the output that supports them, with the actual numbers in.**
An analysis whose conclusions only exist in a chat window is not evidence.

## Safety

Treat the cluster as read-only apart from scratch tables you created yourself.
Never `DROP` or `TRUNCATE` anything outside your own scratch objects.
Do not echo secrets, connection strings or ARNs from `.env` into notebook output - committed notebook outputs are a real leak path.
