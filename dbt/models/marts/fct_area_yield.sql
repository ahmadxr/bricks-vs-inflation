-- Yearly rent per m² divided by price per m², from the March 2026 file.
-- Before empty months, repairs, furniture and tax, for districts and cities.
--
-- gross_yield compares all homes for rent with all homes for sale, so a different mix
-- of homes changes it. matched_yield compares rent and price only within the same
-- compound and number of bedrooms. Use matched_yield for price plus rent.

with ads as (
    select area_id, compound, bedrooms, purpose, egp_per_m2
    from {{ ref('stg_listings') }}
    where snapshot_month = date '2026-03-01'

    union all

    select split_part(area_id, '__', 1), compound, bedrooms, purpose, egp_per_m2
    from {{ ref('stg_listings') }}
    where snapshot_month = date '2026-03-01'
),

medians as (
    select
        area_id,
        percentile_cont(0.5) within group (order by egp_per_m2)
            filter (where purpose = 'rent') as monthly_rent,
        percentile_cont(0.5) within group (order by egp_per_m2)
            filter (where purpose = 'sale') as price,
        count(*) filter (where purpose = 'rent') as n_rent,
        count(*) filter (where purpose = 'sale') as n_sale
    from ads
    group by area_id
),

same_homes as (
    select
        area_id,
        percentile_cont(0.5) within group (order by egp_per_m2)
            filter (where purpose = 'rent') as monthly_rent,
        percentile_cont(0.5) within group (order by egp_per_m2)
            filter (where purpose = 'sale') as price,
        least(
            count(*) filter (where purpose = 'rent'),
            count(*) filter (where purpose = 'sale')
        ) as pairs
    from ads
    where compound is not null and bedrooms is not null
    group by area_id, compound, bedrooms
),

matched as (
    select
        area_id,
        sum(pairs * 12 * monthly_rent / price) / sum(pairs) as matched_yield,
        sum(pairs)::bigint as n_matched
    from same_homes
    where pairs >= 3
    group by area_id
    having sum(pairs) >= 30
)

select
    m.area_id,
    round((12 * m.monthly_rent / m.price)::numeric, 6) as gross_yield,
    round(s.matched_yield::numeric, 6) as matched_yield,
    s.n_matched,
    m.n_rent,
    m.n_sale
from medians as m
left join matched as s using (area_id)
where m.n_rent >= 30 and m.n_sale >= 30
