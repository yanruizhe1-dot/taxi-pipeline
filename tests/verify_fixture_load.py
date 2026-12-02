from pathlib import Path
import sys

import duckdb

from taxi_pipeline.reader import iter_mapped_batches

root = Path(__file__).resolve().parents[1]
source = root / "data" / "sample" / "taxi_20.parquet"
db = (root / sys.argv[1]).resolve() if len(sys.argv) > 1 else root / "scratch" / "taxi_fixture.duckdb"
expected_rows = [r for batch in iter_mapped_batches(source, 7) for r in batch]
expected = {r["record_key"]: r for r in expected_rows}

with duckdb.connect(str(db), read_only=True) as con:
    summary = con.execute(
        "SELECT COUNT(*), COUNT(DISTINCT record_key), "
        "MIN(source_row), MAX(source_row) FROM taxi_data.raw_trips"
    ).fetchone()
    assert summary == (20, 20, 0, 19), f"行数/唯一键/行号不符：{summary}"
    actual = con.execute(
        "SELECT record_key, source_row, vendor_id, trip_distance, "
        "total_amount, extra_probe FROM taxi_data.raw_trips"
    ).fetchall()
    null_pickups = con.execute(
        "SELECT COUNT(*) FROM taxi_data.raw_trips "
        "WHERE tpep_pickup_datetime IS NULL"
    ).fetchone()[0]

assert len(actual) == 20
assert null_pickups == 1
for key, row_no, vendor, distance, total, extra in actual:
    want = expected[key]
    assert row_no == want["source_row"]
    assert vendor == want["vendor_id"]
    assert distance == want["trip_distance"]
    assert total == want["total_amount"]
    assert extra == want["extra_probe"]
print("通过：20/20 行关键字段一致；主键 20 个；空上车时间 1 行。")