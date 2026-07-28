-- session_id alone isn't a unique key in this dataset (see schema.yml note on
-- mart_session_metrics) - the actual grain is session_id + user_id together

select
    session_id,
    user_id,
    count(*) as n
from {{ ref('mart_session_metrics') }}
group by session_id, user_id
having count(*) > 1
