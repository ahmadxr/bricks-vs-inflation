{{ config(materialized='view') }}

select
    row_hash, snapshot_month, purpose, area_id, compound, price_egp, size_m2,
    bedrooms, payment_method, egp_per_m2
from {{ ref('stg_listings_checked') }}
where reason is null
