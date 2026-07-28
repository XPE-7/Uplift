-- only events that happened after the user was assigned to a variant count
-- toward that experiment - otherwise pre-assignment browsing would leak into
-- the "treatment effect" and inflate conversion on both sides

select
    e.user_id,
    e.session_id,
    e.event_time,
    e.event_type,
    e.product_id,
    e.category_code,
    e.brand,
    e.price,
    a.experiment_id,
    a.variant,
    a.assigned_at
from {{ ref('stg_events') }} e
inner join {{ source('raw', 'raw_experiment_assignments') }} a
    on e.user_id = a.user_id
    and e.category_code = a.category_code
where e.event_time >= a.assigned_at
