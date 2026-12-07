# Autoloader S3

A Lakeflow Spark Declarative Pipeline (serverless) that ingests Parquet files from S3 with Auto Loader,
through a Unity Catalog **external volume**, into a bronze → silver medallion flow.

```
S3 bucket ──► External Location ──► External Volume (raw_parquet) ──► bronze.raw_parquet_autoloader ──► silver.orders_clean
```

## Project layout

```
.
├── databricks.yml                         # Bundle config: variables + dev/prod targets
├── resources/
│   ├── autoloader_s3.pipeline.yml         # Pipeline definition (serverless, triggered)
│   └── autoloader_s3.job.yml              # Job: file-arrival trigger → single pipeline task
├── src/autoloader_s3/
│   ├── transformations_sql/               # SQL implementation (default)
│   │   ├── bronze.sql
│   │   └── silver.sql
│   └── transformations_python/            # Equivalent Python implementation
│       ├── bronze.py
│       └── silver.py
└── raw/                                   # Sample orders_part_*.parquet files to upload to S3
```

Only one implementation is deployed at a time, selected by the `pipeline_language` variable (`sql` or `python`).

## Prerequisites

You need a Unity Catalog-enabled workspace, the [Databricks CLI](https://docs.databricks.com/dev-tools/cli/install.html)
(a recent version) authenticated to it, and permission to create external locations (metastore admin or
`CREATE EXTERNAL LOCATION` privilege).

### 1. Put the files in S3

Upload the Parquet files (e.g. the samples in `raw/`) to an S3 prefix:

```bash
aws s3 cp raw/ s3://<your-bucket>/<prefix>/ --recursive
```

### 2. Create an external location (UI automatic setup)

1. In the workspace go to **Catalog** → **External data** → **External Locations** → **Create external location**.
2. Choose the **AWS Quickstart** (automatic setup) option.
3. Enter the bucket name `s3://<your-bucket>`, then click **Generate new token** and **Launch in Quickstart**.
4. In the AWS CloudFormation console that opens, paste the token, accept the IAM acknowledgement, and **Create stack**.
   The stack creates the IAM role and the storage credential for you.
5. Back in Databricks, confirm the external location appears and **Test connection** succeeds.

### 3. Create the schemas and the external volume

The volume must be named `raw_parquet` and live in the bronze schema; the pipeline reads from
`/Volumes/<catalog>/<bronze_schema>/raw_parquet`.

In the UI: **Catalog** → `<catalog>` → `<bronze_schema>` → **Create** → **Volume** → type **External**,
pick the external location from step 2, and set the path to `s3://<your-bucket>/<prefix>`.

Or in SQL:

```sql
CREATE SCHEMA IF NOT EXISTS <catalog>.bronze;
CREATE SCHEMA IF NOT EXISTS <catalog>.silver;

CREATE EXTERNAL VOLUME IF NOT EXISTS <catalog>.bronze.raw_parquet
  LOCATION 's3://<your-bucket>/<prefix>';
```

Check that the files are visible:

```sql
LIST '/Volumes/<catalog>/bronze/raw_parquet';
```

## Running the pipeline

Set the variables to match the objects you created. You can edit the defaults in `databricks.yml`
(`catalog`, `bronze_schema`, `silver_schema`, `pipeline_language`) or pass them on the command line.

```bash
# Validate
databricks bundle validate --profile <profile> --var="catalog=<catalog>"

# Deploy (dev target is the default)
databricks bundle deploy --profile <profile> --var="catalog=<catalog>"

# Run the pipeline
databricks bundle run autoloader_s3 --profile <profile> --var="catalog=<catalog>"
```

To deploy the Python version instead, add `--var="pipeline_language=python"`. Set `workspace.profile`
in the `dev` / `prod` targets of `databricks.yml` if you don't want to pass `--profile` every time.

The pipeline is triggered (not continuous). Each run, Auto Loader picks up only files it hasn't processed yet,
so you can drop new Parquet files in S3 and run it again.

### Automatic runs on file arrival

The bundle also deploys `autoloader_s3_job`, a job with a **file arrival trigger** on
`/Volumes/<catalog>/<bronze_schema>/raw_parquet/` and a single pipeline task that refreshes the pipeline.
Whenever new files land in the S3 prefix behind the volume, the job starts and the pipeline ingests them.

- The trigger only fires for files added **after** the job is deployed; files already present are picked
  up by the first run (manual or triggered).
- The trigger is deployed **unpaused**. If you add `mode: development` to a target, the bundle deploys
  triggers paused instead — unpause the job in the UI to have it fire.
- To start the job manually: `databricks bundle run autoloader_s3_job --var="catalog=<catalog>"`.

### Output tables

| Table | Description |
| --- | --- |
| `<catalog>.<bronze_schema>.raw_parquet_autoloader` | Raw Parquet rows plus `file_path` and `file_modification_time` |
| `<catalog>.<silver_schema>.orders_clean` | Rows with a non-null `order_id`, `_rescued_data` dropped, and `ingested_at` added |

## Cleanup

```bash
databricks bundle destroy --profile <profile> --var="catalog=<catalog>"
```

This removes the pipeline and its tables. It does not touch the external volume, external location, or the S3 files.
