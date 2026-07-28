-- a user should show up at most once per experiment - if the join in
-- stg_experiments ever fans out (e.g. category_code stops being unique per
-- experiment), this is where it'd surface

select
    experiment_id,
    user_id,
    count(*) as n
from {{ ref('mart_experiment_assignments') }}
group by experiment_id, user_id
having count(*) > 1
