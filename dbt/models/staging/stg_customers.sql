select
    customer_id,
    lower(trim(email))  as email,
    upper(country_code) as country_code,
    created_at
from {{ source('raw', 'customers') }}