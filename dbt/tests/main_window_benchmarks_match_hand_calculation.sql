-- Worked out by hand from the sources before this model existed. Real data only.
{{ config(tags=['real_data']) }}
with expected (benchmark, growth) as (
    values
        ('cpi', 0.469), ('usd_official', 0.529), ('usd_parallel_low', 0.003),
        ('usd_parallel_high', -0.093), ('gold', 2.868), ('certificate', 0.528)
)
select e.benchmark, e.growth as expected, b.growth
from expected as e
left join {{ ref('fct_benchmark_growth') }} as b
    on b.benchmark = e.benchmark
    and b.start_month = date '2023-11-01'
    and b.end_month = date '2026-02-01'
where b.growth is null or abs(b.growth - e.growth) > 0.001
