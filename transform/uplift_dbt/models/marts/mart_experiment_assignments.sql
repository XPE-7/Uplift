-- primary experiment analysis table - one row per user per experiment.
-- "converted" just means a purchase event happened anywhere in the post-
-- assignment window for that category, no attribution window cutoff yet

with converted as (
    select
        experiment_id,
        user_id,
        variant,
        assigned_at,
        bool_or(event_type = 'purchase') as converted
    from {{ ref('stg_experiments') }}
    group by experiment_id, user_id, variant, assigned_at
)

select
    experiment_id,
    user_id,
    variant,
    assigned_at::date as assignment_date,
    converted
from converted
