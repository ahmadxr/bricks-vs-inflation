-- Growth in EGP of each alternative over each window, as a fraction.
-- A missing month gives no row, and every_window_has_six_benchmarks then fails.

with macro as (
    select
        month,
        max(value) filter (where series = 'cpi_urban') as cpi,
        max(value) filter (where series = 'usd_official') as usd,
        max(value) filter (where series = 'gold_usd_oz') as gold_usd
    from {{ ref('stg_macro_monthly') }}
    group by month
),

ends as (
    select
        w.start_month,
        w.end_month,
        e.cpi / s.cpi as cpi_ratio,
        e.usd / s.usd as usd_ratio,
        -- Gold is priced in dollars, so its pound growth includes the dollar's.
        (e.gold_usd * e.usd) / (s.gold_usd * s.usd) as gold_ratio,
        -- Bought at the informal rate, sold at the official one. Without an
        -- informal market in the start month, both are the official rate.
        e.usd / coalesce(p.egp_per_usd_low, s.usd) as parallel_low_ratio,
        e.usd / coalesce(p.egp_per_usd_high, s.usd) as parallel_high_ratio,
        -- Interest is paid monthly and put back at the same rate.
        power(
            1 + c.annual_rate / 12.0,
            12 * extract(year from age(w.end_month, w.start_month))
            + extract(month from age(w.end_month, w.start_month))
        ) as certificate_ratio
    from {{ ref('windows') }} as w
    left join macro as s on s.month = w.start_month
    left join macro as e on e.month = w.end_month
    left join {{ ref('parallel_fx') }} as p on p.month = w.start_month
    left join {{ ref('certificate_rates') }} as c on c.month = w.start_month
)

select
    ends.start_month,
    ends.end_month,
    b.benchmark,
    round((b.ratio - 1)::numeric, 6) as growth
from ends
cross join lateral (
    values
        ('cpi', cpi_ratio::double precision),
        ('usd_official', usd_ratio::double precision),
        ('usd_parallel_low', parallel_low_ratio::double precision),
        ('usd_parallel_high', parallel_high_ratio::double precision),
        ('gold', gold_ratio::double precision),
        ('certificate', certificate_ratio::double precision)
) as b (benchmark, ratio)
where b.ratio is not null
