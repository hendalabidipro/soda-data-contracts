select order_id, customer_id, order_status, currency, ordered_at, loaded_at
from {{ source('raw', 'orders') }}