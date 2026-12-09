
  create view "retail"."staging"."stg_customers__dbt_tmp"
    
    
  as (
    select
    customer_id,
    lower(trim(email))  as email,
    upper(country_code) as country_code,
    created_at
from "retail"."raw"."customers"
  );