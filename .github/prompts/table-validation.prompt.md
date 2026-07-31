---
mode: agent
description: Kick off an old-vs-new validation for one table on ACC.
---

Validate the **${input:table:table name, e.g. order_status_update}** table, old pipeline vs new
pipeline, on ACC.

Use the `redshift-jupyter-analysis` skill for the query and notebook mechanics, and
`notebooks/01-table-comparison.ipynb` as the method.

Work through it in this order, and do not skip ahead:

1. **Set up.** Confirm the AWS session is alive, create `notebooks/<table>-validation.ipynb` on
   the `.venv` kernel with the setup cell copied from an existing notebook, and check whether
   the scratch tables already exist before materialising anything.
2. **Read.** Whatever documentation exists for the table, plus every consuming view. Grep the
   changelog for the table name rather than trusting the documentation's list of consumers.
   Collect each view's casts and record selection now.
3. **Confirm the parameters with me** - business key, message key, child array, nested arrays,
   column prefixes, consumers, consumed columns. **Measure the business key**, do not take it
   from the documentation; it has been wrong before. Do not assume this table matches the last
   one you validated.
4. **Era check, then gates 1 and 2, then consumer parity.** Write each finding as a markdown
   cell next to the output that supports it, with the actual numbers in.

Stop and check with me if a gate fails, if a result contradicts step 2, or if a query is about
to run against anything other than the scratch tables.

If the SSO token expires, ask me to run `aws login` and wait - do not try to run it yourself.

Deliverables: the notebook, and a report with a one-line verdict, one row per issue with its
fix target, and a note on what was not tested.
