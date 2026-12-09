select product_id, sku, category, unit_price
from {{ source('raw', 'products') }}