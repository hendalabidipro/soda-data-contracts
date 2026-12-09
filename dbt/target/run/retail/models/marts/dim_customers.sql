
  
    

  create  table "retail"."marts"."dim_customers__dbt_tmp"
  
  
    as
  
  (
    with orders as (
    select
        customer_id,
        count(*)                                        as order_count,
        sum(case when is_revenue then order_amount end) as lifetime_revenue,
        min(ordered_at)                                 as first_order_at,
        max(ordered_at)                                 as last_order_at
    from "retail"."marts"."fct_orders"
    group by customer_id
)

select
    c.customer_id,
    c.email,
    c.country_code,
    c.created_at,
    coalesce(o.order_count, 0)      as order_count,
    coalesce(o.lifetime_revenue, 0) as lifetime_revenue,
    o.first_order_at,
    o.last_order_at
from "retail"."staging"."stg_customers" c
left join orders o on o.customer_id = c.customer_id
  );
  