from pathlib import Path

import duckdb
import pyarrow.parquet as pq

root = Path(__file__).resolve().parents[1]
path = root / "data" / "raw" / "yellow_tripdata_2024-01.parquet"
if not path.is_file():
    raise SystemExit(f"找不到文件：{path}")

parquet = pq.ParquetFile(path)
print("Parquet 元数据行数:", parquet.metadata.num_rows)
print("列数:", parquet.metadata.num_columns)
print("列名:", parquet.schema_arrow.names)

trips = duckdb.read_parquet(str(path))
summary = duckdb.sql("""
    SELECT COUNT(*) AS rows,
           COUNT(*) FILTER (WHERE tpep_pickup_datetime IS NULL) AS missing_pickup,
           MIN(tpep_pickup_datetime) AS earliest_pickup,
           MAX(tpep_pickup_datetime) AS latest_pickup,
           COUNT(*) FILTER (WHERE trip_distance < 0) AS negative_distance
    FROM trips
""").fetchone()

labels = (
    "SQL 读到的行数",
    "上车时间缺失数",
    "最早上车时间",
    "最晚上车时间",
    "负里程数",
)
for label, value in zip(labels, summary):
    print(f"{label}: {value}")