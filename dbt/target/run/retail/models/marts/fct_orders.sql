
  
    

  create  table "retail"."marts"."fct_orders__dbt_tmp"
  
  
    as
  
  (
    with lines as (
    select
        order_id,
        count(*)         as item_count,
        sum(quantity)    as units,
        sum(line_amount) as order_amount
    from "retail"."staging"."stg_order_items"
    group by order_id
)

select
    o.order_id,
    o.customer_id,
    o.order_status,
    o.currency,
    o.ordered_at,
    cast(o.ordered_at as date)                      as order_date,
    coalesce(l.item_count, 0)                       as item_count,
    coalesce(l.units, 0)                            as units,
    coalesce(l.order_amount, 0)                     as order_amount,
    o.order_status not in ('cancelled', 'returned') as is_revenue
from "retail"."staging"."stg_orders" o
left join lines l on l.order_id = o.order_id
  );
  