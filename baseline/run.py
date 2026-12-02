from pathlib import Path
import time

import dlt
from dlt.sources.filesystem import filesystem, read_parquet

root = Path(__file__).resolve().parents[1]
data_dir = root / "data" / "raw"
input_file = data_dir / "yellow_tripdata_2024-01.parquet"
if not input_file.is_file():
    raise SystemExit(f"请先下载官方文件：{input_file}")

files = filesystem(
    bucket_url=str(data_dir.resolve()),
    file_glob=input_file.name,
)
records = (files | read_parquet()).with_name("yellow_trips")
pipeline = dlt.pipeline(
    pipeline_name="taxi_baseline",
    destination="duckdb",
    dataset_name="taxi_data",
    progress=dlt.progress.log(log_period=10, dump_system_stats=False),
)
print(f"Starting import: {input_file.name}", flush=True)
started = time.perf_counter()
info = pipeline.run(records, write_disposition="replace")
elapsed = time.perf_counter() - started
print(info)
print(f"Single-run elapsed: {elapsed:.2f} seconds")
