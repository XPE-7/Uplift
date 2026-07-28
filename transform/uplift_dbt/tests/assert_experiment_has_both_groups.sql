-- fails if any experiment ended up with only one arm - a broken hash split
-- would look exactly like this, all users landing in control or all in treatment

with variant_counts as (
    select
        experiment_id,
        count(distinct variant) as n_variants
    from {{ ref('mart_experiment_assignments') }}
    group by experiment_id
)

select *
from variant_counts
where n_variants < 2
