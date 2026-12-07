CREATE OR REFRESH STREAMING TABLE ${catalog}.${silver_schema}.orders_clean
COMMENT 'Cleaned orders with nulls filtered and rescued data removed'
AS SELECT
  * EXCEPT (_rescued_data),
  current_timestamp() AS ingested_at
FROM STREAM(${catalog}.${bronze_schema}.raw_parquet_autoloader)
WHERE order_id IS NOT NULL;
