-- conversion rate by experiment x variant x device segment.
-- only counting sessions that started after assignment, same logic as
-- stg_experiments - otherwise a user's pre-assignment mobile session would
-- count toward a "device segment" that has nothing to do with the experiment

with user_segments as (
    select distinct
        ea.experiment_id,
        ea.variant,
        ea.user_id,
        ea.converted,
        sm.device_type
    from {{ ref('mart_experiment_assignments') }} ea
    inner join {{ ref('mart_session_metrics') }} sm
        on ea.user_id = sm.user_id
        and sm.session_start >= ea.assignment_date
)

select
    experiment_id,
    variant,
    device_type,
    count(distinct user_id) as n_users,
    count(distinct case when converted then user_id end) as n_converted,
    round(
        count(distinct case when converted then user_id end)::double
        / nullif(count(distinct user_id), 0),
        4
    ) as conversion_rate
from user_segments
group by experiment_id, variant, device_type
