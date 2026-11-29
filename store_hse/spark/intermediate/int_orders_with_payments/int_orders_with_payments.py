import argparse
import os
from datetime import datetime, timedelta

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

BUCKET = 'de-course'

STG_ORDERS_PATH = f"s3a://{BUCKET}/staging/stg_orders"
STG_PAYMENTS_PATH = f"s3a://{BUCKET}/staging/stg_payments"
INT_ORDERS_PATH = f"s3a://{BUCKET}/intermediate/int_orders_with_payments"

spark = (
    SparkSession.builder
    .config("spark.hadoop.fs.s3a.endpoint", os.environ.get('MINIO_ENDPOINT'))
    .config("spark.hadoop.fs.s3a.access.key", os.environ.get('MINIO_ROOT_USER'))
    .config("spark.hadoop.fs.s3a.secret.key", os.environ.get('MINIO_ROOT_PASSWORD'))
    .config("spark.hadoop.fs.s3a.path.style.access", "true")
    .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false")
    .config("spark.sql.sources.partitionOverwriteMode", "dynamic")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

parser = argparse.ArgumentParser()
parser.add_argument(
    "--load-date",
    required=True,
    help="Дата запуска загрузки, ГГГГ-ММ-ДД"
)
args = parser.parse_args()

load_date = datetime.strptime(args.load_date, "%Y-%m-%d").date()
start_date = load_date - timedelta(days=3)

# 1.
df_orders = (
    spark.read.parquet(STG_ORDERS_PATH)
    .filter(
        (F.col("order_date") >= start_date)
        & (F.col("order_date") < load_date)
    )
)

df_payments = (
    spark.read.parquet(STG_PAYMENTS_PATH)
    .filter(
        ((F.col("paid_dt") >= start_date)
         & (F.col("paid_dt") < load_date))
        | F.col("paid_dt").isNull()
    )
)

# 2.
successful_payment = (
    (F.col("payment_status") == "success")
    & (~F.col("is_refund"))
)

# 3.
df_order_payments = (
    df_payments
    .groupBy("order_id")
    .agg(
        F.count(
            F.when(successful_payment, 1)
        ).alias("successful_payments_count"),

        F.coalesce(
            F.sum(F.when(successful_payment, F.col("amount"))),
            F.lit(0)
        ).alias("paid_amount"),

        F.coalesce(
            -F.sum(F.when(F.col("is_refund"), F.col("amount"))),
            F.lit(0)
        ).alias("refunded_amount"),

        F.min(
            F.when(successful_payment, F.col("paid_at"))
        ).alias("first_paid_at"),

        F.count(
            F.when(F.col("payment_status") == "success", 1)
        ).alias("success_operations_count"),

        F.count(
            F.when(F.col("payment_status") == "failed", 1)
        ).alias("failed_operations_count"),

        F.count(
            F.when(F.col("payment_status") == "pending", 1)
        ).alias("pending_operations_count"),
    )
)

# 4.
df_joined = df_orders.join(
    df_order_payments,
    on="order_id",
    how="left"
)

# 5.
zero_columns = [
    "successful_payments_count",
    "paid_amount",
    "refunded_amount",
    "success_operations_count",
    "failed_operations_count",
    "pending_operations_count",
]

for column in zero_columns:
    df_joined = df_joined.withColumn(
        column,
        F.coalesce(F.col(column), F.lit(0))
    )

# 6.
df_result = (
    df_joined
    .select(
        F.col("order_id"),
        F.col("customer_id"),
        F.col("ordered_at"),
        F.col("order_date"),
        F.col("order_status"),
        F.col("order_amount"),
        F.col("is_test_order"),
        F.col("successful_payments_count"),
        F.col("paid_amount"),
        F.col("refunded_amount"),

        (F.col("paid_amount") - F.col("refunded_amount"))
        .alias("net_paid_amount"),

        F.col("first_paid_at"),

        (
            (F.col("order_status") == "paid")
            & (F.col("successful_payments_count") > 0)
        ).alias("is_confirmed"),

        F.col("success_operations_count"),
        F.col("failed_operations_count"),
        F.col("pending_operations_count"),
    )
)

# 7.
(
    df_result.write
    .format("parquet")
    .mode("overwrite")
    .partitionBy("order_date")
    .save(INT_ORDERS_PATH)
)

print(f"Сохранено: {INT_ORDERS_PATH}")

spark.stop()
