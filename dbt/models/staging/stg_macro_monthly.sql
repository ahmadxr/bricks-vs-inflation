{{ config(materialized='view') }}

select month, series, value, source_url, retrieved_on
from {{ source('raw', 'macro_monthly') }}
