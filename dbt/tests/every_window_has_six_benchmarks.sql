-- A missing month would silently remove a benchmark, so count them.
select w.start_month, w.end_month, count(b.growth) as found
from {{ ref('windows') }} as w
left join {{ ref('fct_benchmark_growth') }} as b using (start_month, end_month)
group by w.start_month, w.end_month
having count(b.growth) <> 6
