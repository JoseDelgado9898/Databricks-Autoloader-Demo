CREATE OR REFRESH STREAMING TABLE ${catalog}.${bronze_schema}.raw_parquet_autoloader
COMMENT 'Raw parquet files ingested from S3 via Auto Loader'
AS SELECT
  *,
  _metadata.file_path,
  _metadata.file_modification_time
FROM STREAM(read_files(
  '/Volumes/${catalog}/${bronze_schema}/raw_parquet',
  format => 'parquet'
));
