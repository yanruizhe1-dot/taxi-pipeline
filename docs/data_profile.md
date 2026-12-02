# 2024 年 1 月 Yellow Taxi 原始数据概况

> 对应教程 10/20；实际核对日期：2026-10-29。此处只读检查原始文件，没有清洗或改写数据。

## 输入与方法

- 文件：`data/raw/yellow_tripdata_2024-01.parquet`。
- 来源：[纽约市 TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)。文件大小和 SHA-256 见 [data_inventory.md](data_inventory.md)。
- 脚本：`baseline/inspect_tlc.py`。PyArrow 读取 Parquet 元数据，DuckDB 直接查询同一文件。
- 复现命令（在项目根目录的 PowerShell 中）：` .\.venv\Scripts\python.exe .\baseline\inspect_tlc.py`。

## 重点字段

| 字段 | 含义 |
|---|---|
| `tpep_pickup_datetime` | 计价器开始计费的日期和时间。 |
| `tpep_dropoff_datetime` | 计价器结束计费的日期和时间。 |
| `trip_distance` | 计价器报告的行程距离，单位是英里。 |
| `fare_amount` | 按时间和距离计算的表计车费，不等于包含其他费用的 `total_amount`。 |

字段含义依据：[TLC Yellow Taxi Data Dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf)。

## 实测结果

| 指标 | 结果 | 如何取得 |
|---|---:|---|
| Parquet 元数据行数 | 2,964,624 | `ParquetFile.metadata.num_rows` |
| DuckDB 直接读取的行数 | 2,964,624 | `COUNT(*)` |
| 列数 | 19 | `ParquetFile.metadata.num_columns` |
| 上车时间缺失数 | 0 | `tpep_pickup_datetime IS NULL` |
| 最早上车时间 | 2002-12-31 22:59:39 | `MIN(tpep_pickup_datetime)` |
| 最晚上车时间 | 2024-02-01 00:01:15 | `MAX(tpep_pickup_datetime)` |
| 负里程数 | 0 | `trip_distance < 0` |

文件中的 19 个列名：

```text
VendorID, tpep_pickup_datetime, tpep_dropoff_datetime, passenger_count,
trip_distance, RatecodeID, store_and_fwd_flag, PULocationID, DOLocationID,
payment_type, fare_amount, extra, mta_tax, tip_amount, tolls_amount,
improvement_surcharge, total_amount, congestion_surcharge, Airport_fee
```

## 解释与待调查点

- Parquet 元数据行数与 DuckDB 直接查询行数相同，说明这份文件可读取，且这两种方法得到的总行数一致。这还不是“导入目标数据库后行数一致”的验证；后者属于下一步基线导入。
- 最早上车时间落在 2002 年，最晚时间落在 2024 年 2 月 1 日；文件名虽为 2024 年 1 月，记录时间仍可能超出该月份。先保留原始记录，后续统计超出月份的数量并调查原因，不凭日期直接删除。
- 上车时间缺失数和负里程数为 0，仅说明这两个特定检查没有命中；不能推断其他字段或每条记录都准确。TLC 也不保证原始行程记录完全准确。
