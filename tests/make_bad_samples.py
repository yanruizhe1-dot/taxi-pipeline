from pathlib import Path
import shutil

import pyarrow as pa
import pyarrow.parquet as pq

root = Path(__file__).resolve().parents[1]
folder = root / "data" / "sample"
names = ["changed_probe.parquet", "bad.parquet", "missing_columns.parquet"]
for name in names:
    if (folder / name).exists():
        raise SystemExit(f"测试文件已存在，请先检查，未覆盖：{folder / name}")
shutil.copy2(folder / "taxi_20.parquet", folder / "changed_probe.parquet")
(folder / "bad.parquet").write_text("这不是 Parquet", encoding="utf-8")
pq.write_table(pa.table({"VendorID": [1]}), folder / "missing_columns.parquet")
print("已建立 3 个测试文件")