-- Staging: clean 1:1 copy of the landing data (types, names, duplicates). Internal: never read by other pairs.
-- In your product replace ref('observations_sample') by source('<landing>', '<table>') (declare it in _staging.yml).
with landing as (
    select * from {{ ref('observations_sample') }}
)
select distinct                                   -- a retried load can deliver the same row twice
    cast(entity_id as string)      as entity_id,
    cast(observed_at as timestamp) as observed_at, -- UTC (global policy GP-2)
    cast(value as {{ 'float64' if target.type == 'bigquery' else 'double' }}) as value   -- 64-bit: no type name common to both
from landing
where entity_id is not null
{% if var('run_date') %}
  and cast(observed_at as date) <= cast('{{ var("run_date") }}' as date)   -- idempotent by date: only what was known that day
{% endif %}
