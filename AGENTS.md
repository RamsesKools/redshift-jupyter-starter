# AGENTS.md

Starter workspace for Redshift analysis from Jupyter.
See [README.md](README.md) for setup.

## Read this first

[`.agents/skills/redshift-jupyter-analysis/SKILL.md`](.agents/skills/redshift-jupyter-analysis/SKILL.md) is the operating manual for this repo: notebook editing channel, the setup-cell pattern, ACC/PRD target selection, what to do when the SSO token expires, and the Redshift SQL pitfalls.
Read it before running anything against the cluster.

## Non-negotiables

- **ACC unless told otherwise.** Say which environment produced any number you report.
- **The cluster is read-only** apart from scratch tables you created yourself.
- **Never run `aws login` yourself.** It needs a browser and a human.
  Ask, then wait.
- **Never echo secrets, connection strings or ARNs** from `.env` into notebook output or chat.
- **Never edit raw `.ipynb` JSON.** Use the editor's notebook tools.
- **Write findings as markdown cells** next to the output that proves them, with real numbers.
  An analysis whose conclusions only exist in chat is not evidence.

## Environment

`uv` project.
`uv sync` builds `.venv` and installs `redshift_analysis` into it.
Never call bare `python`/`python3`; use `uv run`.
