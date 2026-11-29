import os

from pyspark.sql import SparkSession


PG = dict(
    host='postgres',
    port=5432,
    dbname=os.environ.get('POSTGRES_DB'),
    user=os.environ.get('POSTGRES_USER'),
    password=os.environ.get('POSTGRES_PASSWORD'),
)

BUCKET = 'de-course'
CUSTOMERS_PATH = f"s3a://{BUCKET}/raw/customers"

spark = (
    SparkSession.builder
    .config("spark.hadoop.fs.s3a.endpoint",
            os.environ.get('MINIO_ENDPOINT'))
    .config("spark.hadoop.fs.s3a.access.key",
            os.environ.get('MINIO_ROOT_USER'))
    .config("spark.hadoop.fs.s3a.secret.key",
            os.environ.get('MINIO_ROOT_PASSWORD'))
    .config("spark.hadoop.fs.s3a.path.style.access", "true")
    .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false")
    .getOrCreate()
)

jdbc = dict(
    url=f"jdbc:postgresql://{PG['host']}:{PG['port']}/{PG['dbname']}",
    user=PG['user'],
    password=PG['password'],
    driver='org.postgresql.Driver',
)

# Полный снимок справочника
query = """
    SELECT customer_id
         , registered_at
         , city
         , acquisition_channel
    FROM public.customers
"""

df_customers = (
    spark.read.format("jdbc")
    .option("query", query)
    .options(**jdbc)
    .load()
)

# Полная перезапись: overwrite без partitionBy
(
    df_customers.write
    .format("parquet")
    .mode("overwrite")
    .save(CUSTOMERS_PATH)
)

print(f"Сохранено: {CUSTOMERS_PATH}, строк: {df_customers.count()}")

spark.stop()


# Задание 1.1. Ответы на вопросы

# 1. Query содержит все четыре колонки справочника:customer_id, registered_at, city, acquisition_channel.

# 2. WHERE не нужен, так как customers — небольшой справочник, который загружается полным снимком. Необходимо получить все строки таблицы.

# 3. Партиционирование не требуется, поскольку справочник customers имеет небольшой объём и загружается целиком. Разделение на партиции приведёт к лишним накладным расходам.

# 4. Окно в 3 дня не применяется, так как customers загружается полным снимком при каждом запуске. Это позволяет учитывать изменения всех клиентов, независимо от даты их регистрации.

# 5. Проверка sink_has_data не требуется, так как независимо от наличия данных в приёмнике выполняется полная загрузка справочника с перезаписью через overwrite. Идемпотентность обеспечивается режимом overwrite. При неизменных исходных данных повторный запуск заменяет предыдущий снимок и не создаёт дубликатов.
