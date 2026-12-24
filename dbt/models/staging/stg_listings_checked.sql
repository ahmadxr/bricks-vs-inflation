{{ config(materialized='table') }}

-- Every apartment, with its area and the first rule it breaks (reason).
-- stg_listings and stg_listings_rejected are the two halves of this table.

with apartments as (
    select
        row_hash,
        snapshot_month,
        purpose,
        price_egp,
        size_m2,
        -- The February 2026 file leaves bedrooms empty for studios.
        case
            when bedrooms is null and snapshot_month = date '2026-02-01' then 0
            else bedrooms
        end as bedrooms,
        payment_method,
        nullif(regexp_replace(trim(compound), '\s+', ' ', 'g'), '') as compound,
        regexp_replace(
            regexp_replace(trim(location_raw), '\s+', ' ', 'g'), ' ?, ?', ', ', 'g'
        ) as address
    from {{ source('raw', 'listings') }}
    where property_type = 'apartment'
),

addressed as (
    select
        *,
        -- the last three parts: district, town, governorate
        array_to_string(
            parts[greatest(1, cardinality(parts) - 2):cardinality(parts)], ', '
        ) as place,
        parts[cardinality(parts)] as governorate
    from (select *, string_to_array(address, ', ') as parts from apartments) as split
),

located as (
    -- The most specific match wins: full address, then district, then governorate.
    select
        l.row_hash,
        l.snapshot_month,
        l.purpose,
        coalesce(whole.area_id, district.area_id, governorate.area_id) as area_id,
        coalesce(whole.city, district.city) as city,
        coalesce(whole.compound, district.compound, l.compound) as compound,
        l.price_egp,
        l.size_m2,
        l.bedrooms,
        l.payment_method,
        l.price_egp / nullif(l.size_m2, 0) as egp_per_m2
    from addressed as l
    left join {{ ref('area_alias') }} as whole on whole.place = l.address
    left join {{ ref('area_alias') }} as district on district.place = l.place
    left join {{ ref('area_alias') }} as governorate on governorate.place = l.governorate
),

basic_rules as (
    select
        *,
        case
            when area_id = 'out_of_scope' then 'out_of_scope'
            when price_egp is null or price_egp <= 0 then 'missing_price'
            when size_m2 is null or size_m2 <= 0 then 'missing_size'
            when size_m2 not between 30 and 500 then 'size_out_of_range'
        end as basic_reason
    from located
),

typical_price as (
    -- By city, because many districts have too few ads for a steady median.
    select
        city,
        snapshot_month,
        purpose,
        percentile_cont(0.5) within group (order by egp_per_m2) as median_egp_per_m2
    from basic_rules
    where basic_reason is null
    group by city, snapshot_month, purpose
),

price_rule as (
    select
        b.*,
        case
            when b.basic_reason is not null then b.basic_reason
            when b.egp_per_m2 not between t.median_egp_per_m2 / 5 and t.median_egp_per_m2 * 5
                then 'price_out_of_range'
        end as price_reason
    from basic_rules as b
    left join typical_price as t
        on t.city is not distinct from b.city
        and t.snapshot_month = b.snapshot_month
        and t.purpose = b.purpose
),

numbered as (
    -- Reposts of one ad: same date, purpose, area, compound, size, bedrooms and price.
    select
        *,
        row_number() over (
            partition by
                price_reason, snapshot_month, purpose, area_id, compound,
                size_m2, bedrooms, price_egp
            order by row_hash
        ) as copy_number
    from price_rule
)

select
    row_hash,
    snapshot_month,
    purpose,
    area_id,
    city,
    compound,
    price_egp,
    size_m2,
    bedrooms,
    payment_method,
    egp_per_m2,
    case
        when price_reason is not null then price_reason
        when copy_number > 1 then 'duplicate'
    end as reason
from numbered
