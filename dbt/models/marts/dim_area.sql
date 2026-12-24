-- One row per district, plus one row per city (area_id without the double underscore).
with districts as (
    select distinct area_id, area_name, city, is_new_city, lat, lon
    from {{ ref('area_alias') }}
    where area_id <> 'out_of_scope'
)

select area_id, 'district' as level, area_name, city, is_new_city, lat, lon
from districts

union all

select
    split_part(area_id, '__', 1) as area_id,
    'city' as level,
    city as area_name,
    city,
    is_new_city,
    -- The city's own coordinates when known, otherwise the middle of its districts.
    round(coalesce(max(lat) filter (where area_id like '%\_\_not\_stated'), avg(lat))::numeric, 2)::double precision,
    round(coalesce(max(lon) filter (where area_id like '%\_\_not\_stated'), avg(lon))::numeric, 2)::double precision
from districts
group by split_part(area_id, '__', 1), city, is_new_city
