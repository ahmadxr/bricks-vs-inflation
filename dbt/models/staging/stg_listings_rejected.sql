{{ config(materialized='view') }}

select row_hash, reason
from {{ ref('stg_listings_checked') }}
where reason is not null
