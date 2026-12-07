from pyspark import pipelines as dp

catalog = spark.conf.get("catalog")
bronze_schema = spark.conf.get("bronze_schema")
volume_path = f"/Volumes/{catalog}/{bronze_schema}/raw_parquet"


@dp.table(
    comment="Raw parquet files ingested from S3 via Auto Loader",
    name=f'{catalog}.{bronze_schema}.raw_parquet_autoloader',
)
def raw_parquet_autoloader():
    return (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "parquet")
        .load(volume_path)
        .select("*", "_metadata.file_path", "_metadata.file_modification_time")
    )
