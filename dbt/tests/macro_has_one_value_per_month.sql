select month, series
from {{ ref('stg_macro_monthly') }}
group by month, series
having count(*) <> 1 or bool_or(value is null)
