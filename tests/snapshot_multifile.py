import hashlib
from pathlib import Path

import duckdb

root = Path(__file__).resolve().parents[1]
db = root / "scratch" / "multi_sample.duckdb"
with duckdb.connect(str(db), read_only=True) as con:
    summary = con.execute(
        "SELECT COUNT(*), COUNT(DISTINCT record_key), COUNT(DISTINCT source_file) "
        "FROM taxi_data.raw_trips"
    ).fetchone()
    keys = con.execute(
        "SELECT record_key FROM taxi_data.raw_trips ORDER BY record_key"
    ).fetchall()
digest = hashlib.sha256()
for (key,) in keys:
    digest.update((key + "\n").encode("utf-8"))
print("行数、不同键数、来源文件数:", summary)
print("排序后键集合 SHA-256:", digest.hexdigest())