select
    session_id,
    user_id,
    session_start,
    session_end,
    date_diff('second', session_start, session_end) as duration_seconds,
    event_count as page_depth,
    -- there's no device field anywhere in the source data, so this is a proxy:
    -- sessions with more than 5 events tend to be longer desktop browsing
    -- sessions rather than quick mobile check-ins. rough, but good enough to
    -- slice segments by - real device data would replace this outright
    case when event_count > 5 then 'desktop' else 'mobile' end as device_type,
    added_to_cart,
    purchased
from {{ ref('stg_sessions') }}
