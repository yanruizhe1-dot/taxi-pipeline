from datetime import datetime, timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

root = Path(__file__).resolve().parents[1]
out_dir = root / "data" / "sample"
out_dir.mkdir(parents=True, exist_ok=True)

schema = pa.schema([
    pa.field("VendorID", pa.int64()),
    pa.field("tpep_pickup_datetime", pa.timestamp("us")),
    pa.field("tpep_dropoff_datetime", pa.timestamp("us")),
    pa.field("trip_distance", pa.float64()),
    pa.field("total_amount", pa.float64()),
    pa.field("extra_probe", pa.string()),
])


def make_rows(n: int) -> list[dict]:
    rows = []
    start = datetime(2024, 1, 1, 8, 0)
    for i in range(n):
        pickup = start + timedelta(minutes=i)
        rows.append({
            "VendorID": 1,
            "tpep_pickup_datetime": pickup,
            "tpep_dropoff_datetime": pickup + timedelta(minutes=10),
            "trip_distance": float(i + 1),
            "total_amount": float(i + 10),
            "extra_probe": "fixture",
        })
    rows[3]["trip_distance"] = -1.0             # 1 个负里程
    rows[4]["tpep_pickup_datetime"] = None       # 1 个空上车时间
    rows[5]["tpep_pickup_datetime"] = datetime(2024, 2, 1, 0, 0)  # 1 个跨月
    rows[15] = dict(rows[14])                    # 内容完全相同的两行
    return rows


for n in (20, 2000):
    path = out_dir / f"taxi_{n}.parquet"
    pq.write_table(pa.Table.from_pylist(make_rows(n), schema=schema), path)
    print(f"{path.relative_to(root)}: {pq.ParquetFile(path).metadata.num_rows} 行")