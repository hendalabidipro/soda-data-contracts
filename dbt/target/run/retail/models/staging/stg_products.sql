
  create view "retail"."staging"."stg_products__dbt_tmp"
    
    
  as (
    select product_id, sku, category, unit_price
from "retail"."raw"."products"
  );