-- Each area's price growth measured against each benchmark.
-- Numbers come from the main price rule. The verdict also has to hold under the
-- two stricter rules, because very low 2023 prices can overstate growth.

{% set min_compounds = 10 %}

with real_by_rule as (
    select
        g.*,
        b.benchmark,
        b.growth as benchmark_growth,
        (1 + g.growth) / (1 + b.growth) - 1 as real_return,
        (1 + g.growth_lo) / (1 + b.growth) - 1 as real_lo,
        (1 + g.growth_hi) / (1 + b.growth) - 1 as real_hi
    from {{ source('raw', 'area_growth') }} as g
    inner join {{ ref('fct_benchmark_growth') }} as b using (start_month, end_month)
),

agreement as (
    select
        area_id,
        start_month,
        end_month,
        benchmark,
        count(*) = 3 and bool_and(real_lo > 0) as always_beat,
        count(*) = 3 and bool_and(real_hi < 0) as always_lost,
        min(n_compounds) >= {{ min_compounds }} as enough_compounds
    from real_by_rule
    group by area_id, start_month, end_month, benchmark
)

select
    r.area_id,
    r.start_month,
    r.end_month,
    r.benchmark,
    round(r.growth::numeric, 6) as growth,
    round(r.growth_lo::numeric, 6) as growth_lo,
    round(r.growth_hi::numeric, 6) as growth_hi,
    round(r.median_growth::numeric, 6) as median_growth,
    round(r.real_return::numeric, 6) as real_return,
    round(r.real_lo::numeric, 6) as real_lo,
    round(r.real_hi::numeric, 6) as real_hi,
    case
        when a.enough_compounds and a.always_beat then 'beat'
        when a.enough_compounds and a.always_lost then 'lost'
        else 'too_close'
    end as verdict,
    -- How much lower than asking the end price could be before the win is gone.
    round((1 - (1 + r.benchmark_growth) / (1 + r.growth))::numeric, 6) as safety_margin,
    r.n_start,
    r.n_end,
    r.n_compounds,
    a.enough_compounds
from real_by_rule as r
inner join agreement as a using (area_id, start_month, end_month, benchmark)
where r.price_rule = 5
