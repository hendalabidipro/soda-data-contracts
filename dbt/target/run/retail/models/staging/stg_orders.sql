
  create view "retail"."staging"."stg_orders__dbt_tmp"
    
    
  as (
    select order_id, customer_id, order_status, currency, ordered_at, loaded_at
from "retail"."raw"."orders"
  );