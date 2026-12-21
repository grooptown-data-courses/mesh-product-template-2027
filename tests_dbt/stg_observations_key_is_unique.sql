-- Singular test: returns the rows that break the rule; dbt fails if there is any.
-- (entity_id, observed_at) is the key of staging: the duplicate of the seed must be gone.
select entity_id, observed_at, count(*) as n
from {{ ref('stg_observations') }}
group by entity_id, observed_at
having count(*) > 1
