-- clean_events.py already filters null user_id/event_type and negative price,
-- but keeping the same guard here means this model still holds up if someone
-- points the source at a different (less clean) table later

select
    user_id,
    session_id,
    event_time,
    event_time::date as event_date,
    event_type,
    product_id,
    category_code,
    brand,
    price
from {{ source('raw', 'raw_events') }}
where price is not null
  and price >= 0
