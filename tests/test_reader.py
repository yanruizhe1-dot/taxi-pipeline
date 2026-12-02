from pathlib import Path

from taxi_pipeline.reader import iter_mapped_batches

root = Path(__file__).resolve().parents[1]
sample = root / "data" / "sample" / "taxi_20.parquet"


def all_rows(batch_size):
    return [row for batch in iter_mapped_batches(sample, batch_size) for row in batch]


def test_source_rows_and_keys_are_stable():
    rows_7 = all_rows(7)
    rows_3 = all_rows(3)
    assert len(rows_7) == len(rows_3) == 20
    assert [r["source_row"] for r in rows_7] == list(range(20))
    assert [r["record_key"] for r in rows_7] == [r["record_key"] for r in rows_3]
    assert len({r["record_key"] for r in rows_7}) == 20
    assert rows_7[14]["trip_distance"] == rows_7[15]["trip_distance"]
    assert rows_7[14]["record_key"] != rows_7[15]["record_key"]
    assert all(r["source_file"] == "data/sample/taxi_20.parquet" for r in rows_7)
    assert all(r["extra_probe"] == "fixture" for r in rows_7)