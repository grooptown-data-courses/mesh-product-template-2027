-- OUTPUT PORT: the only table other pairs read (dbt source() on their side), described by
-- contracts/observations_daily.odcs.yaml. Changing a column here = changing the contract (BRIEF §4.2:
-- add a column = minor version; rename / remove / change meaning = new major version).
select
    entity_id,
    cast(observed_at as date)  as day,
    count(*)                   as n_observations,
    round(avg(value), 3)       as avg_value,
    min(value)                 as min_value,
    max(value)                 as max_value
from {{ ref('stg_observations') }}
group by entity_id, cast(observed_at as date)
