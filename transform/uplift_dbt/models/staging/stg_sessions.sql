select
    session_id,
    user_id,
    min(event_time) as session_start,
    max(event_time) as session_end,
    count(*) as event_count,
    bool_or(event_type = 'cart') as added_to_cart,
    bool_or(event_type = 'purchase') as purchased
from {{ ref('stg_events') }}
group by session_id, user_id
