-- Daily row volume and NULL fill rate for one column, over one landing window.
--
-- Braced placeholders below are filled in by
--   run_sql_file(path, table=..., column=..., start_date=...)
-- which calls str.format on this text, so any literal brace here would break it.
-- Keep reusable SQL here rather than in the cell: it stays diffable in git, and an
-- agent can be pointed at the file instead of regenerating the query every run.
select
    _meta_landing_partition::date as landing_date
    , count(*)                    as row_count
    , count({column})             as filled
    , count(*) - count({column})  as nulls
    , count(distinct _meta_filename) as files
from {table}
where _meta_landing_partition::date >= '{start_date}'
group by 1
order by 1;
