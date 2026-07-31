-- Cheapest possible proof that the credentials, endpoint and database all line up.
-- Run this first. If it fails, nothing else in the notebook is worth debugging yet.
select
    current_database() as database_name
    , current_user     as database_user
    , current_timestamp as database_time;
