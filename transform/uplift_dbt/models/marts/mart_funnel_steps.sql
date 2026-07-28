select
    session_id,
    user_id,
    min(case when event_type = 'view' then event_time end) as viewed_at,
    min(case when event_type = 'cart' then event_time end) as carted_at,
    min(case when event_type = 'purchase' then event_time end) as purchased_at,
    bool_or(event_type = 'view') as viewed,
    bool_or(event_type = 'cart') as carted,
    bool_or(event_type = 'purchase') as purchased
from {{ ref('stg_events') }}
group by session_id, user_id
