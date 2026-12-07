from pyspark import pipelines as dp
from pyspark.sql import functions as F

catalog = spark.conf.get("catalog")
bronze_schema = spark.conf.get("bronze_schema")
silver_schema = spark.conf.get("silver_schema")

@dp.table(
    comment="Cleaned orders with nulls filtered and rescued data removed",
    name=f"{catalog}.{silver_schema}.orders_clean"
)
def orders_clean():
    return (
        spark.readStream.table(f"{catalog}.{bronze_schema}.raw_parquet_autoloader")
        .filter(F.col("order_id").isNotNull())
        .drop("_rescued_data")
        .withColumn("ingested_at", F.current_timestamp())
    )
