
  create view "retail"."staging"."stg_order_items__dbt_tmp"
    
    
  as (
    select
    order_item_id,
    order_id,
    product_id,
    quantity,
    unit_price,
    quantity * unit_price as line_amount
from "retail"."raw"."order_items"
  );