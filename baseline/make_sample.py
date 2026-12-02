from datetime import datetime
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

root = Path(__file__).resolve().parents[1]
output = root / "data" / "sample" / "tiny_trips.parquet"
output.parent.mkdir(parents=True, exist_ok=True)

rows = [
    {"trip_id": 1, "pickup_at": datetime(2024, 1, 1, 8), "distance_km": 1.2},
    {"trip_id": 2, "pickup_at": datetime(2024, 1, 1, 9), "distance_km": 3.4},
    {"trip_id": 3, "pickup_at": datetime(2024, 1, 2, 10), "distance_km": 0.0},
]

pq.write_table(pa.Table.from_pylist(rows), output)
print(f"Wrote {len(rows)} rows to {output}")