-- Every raw apartment must be in exactly one of the clean and rejected tables.
with placed as (
    select row_hash from {{ ref('stg_listings') }}
    union all
    select row_hash from {{ ref('stg_listings_rejected') }}
)
select raw.row_hash, count(placed.row_hash) as times
from {{ source('raw', 'listings') }} as raw
left join placed using (row_hash)
where raw.property_type = 'apartment'
group by raw.row_hash
having count(placed.row_hash) <> 1
