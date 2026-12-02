# 数据清单

## 2024 年 1 月 Yellow Taxi 行程数据

- 数据来源：[纽约市 TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)，页面中的 `2024 → January → Yellow Taxi Trip Records (PARQUET)`。
- 文件直达链接：https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet
- 本地保存路径：`data/raw/yellow_tripdata_2024-01.parquet`。
- 下载与核对日期：2026-10-29（Asia/Shanghai）。
- 文件大小：49,961,641 字节。
- SHA-256：`C4D59DA7BBC8ABAEEEB1727947EE93D9891A71ACB42854BD80DB1571B2030510`。
- Parquet 元数据：2,964,624 行、19 列。

## 核对方法

在项目根目录的 PowerShell 中运行：

```powershell
$p = 'data\raw\yellow_tripdata_2024-01.parquet'
Get-Item -LiteralPath $p | Select-Object Name,Length,LastWriteTime
Get-FileHash -LiteralPath $p -Algorithm SHA256
.\.venv\Scripts\python.exe -c "import pyarrow.parquet as pq; f=pq.ParquetFile('data/raw/yellow_tripdata_2024-01.parquet'); print('行数:', f.metadata.num_rows, '列数:', f.metadata.num_columns)"
```

核对时应与上面的字节数、SHA-256、行数和列数一致。SHA-256 用于确认之后使用的是同一份原始文件；Parquet 元数据能证明文件可读取，但不代表每条行程都准确。TLC 提醒其原始记录可能存在不准确之处。原始文件保留在本机，`data/raw/` 已列入项目根目录的 `.gitignore`。
