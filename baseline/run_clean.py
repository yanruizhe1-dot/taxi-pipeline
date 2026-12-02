from datetime import datetime
import json
from pathlib import Path
import time

import dlt
import duckdb
import pyarrow
import pyarrow.parquet as pq
from dlt.sources.filesystem import filesystem, read_parquet

root = Path(__file__).resolve().parents[1]
source = root / "data" / "raw" / "yellow_tripdata_2024-01.parquet"
scratch = root / "scratch"
if not source.is_file():
    raise SystemExit(f"找不到输入文件：{source}")
scratch.mkdir(exist_ok=True)

# 时间戳使每次运行都有新的 dlt 状态和新的数据库；不会触碰旧基线。
run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
pipeline_name = f"taxi_baseline_clean_{run_id}"
db_path = scratch / f"{pipeline_name}.duckdb"
if db_path.exists():
    raise SystemExit(f"目标数据库已存在，请稍后重新运行：{db_path}")

files = filesystem(bucket_url=str(source.parent), file_glob=source.name)
records = (files | read_parquet()).with_name("yellow_trips")
pipeline = dlt.pipeline(
    pipeline_name=pipeline_name,
    destination=dlt.destinations.duckdb(str(db_path)),
    dataset_name="taxi_data",
    pipelines_dir=str(scratch / "baseline_dlt_state"),
    progress=dlt.progress.log(log_period=10, dump_system_stats=False),
)

print(f"开始完整基线：{source.name}", flush=True)
print(f"新数据库：{db_path}", flush=True)
started = time.perf_counter()
load_info = pipeline.run(records, write_disposition="replace")
elapsed = time.perf_counter() - started
print(load_info, flush=True)
if load_info.has_failed_jobs:
    raise SystemExit("有失败任务；暂不记录为成功基线")

result = {
    "pipeline_name": pipeline_name,
    "db_path": str(db_path),
    "source_rows": pq.ParquetFile(source).metadata.num_rows,
    "elapsed_seconds": round(elapsed, 2),
    "python": __import__("platform").python_version(),
    "dlt": dlt.__version__,
    "duckdb": duckdb.__version__,
    "pyarrow": pyarrow.__version__,
}
(scratch / "baseline_clean_result.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(f"完整过程耗时：{elapsed:.2f} 秒", flush=True)
print("结果已写入 scratch/baseline_clean_result.json", flush=True)
