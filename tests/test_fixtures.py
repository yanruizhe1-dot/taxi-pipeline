from datetime import datetime
from pathlib import Path

import pyarrow.parquet as pq
import pytest

root = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("n", [20, 2000])
def test_fixture_has_known_answers(n):
    path = root / "data" / "sample" / f"taxi_{n}.parquet"
    rows = pq.read_table(path).to_pylist()
    assert len(rows) == n
    assert sum(r["tpep_pickup_datetime"] is None for r in rows) == 1
    assert sum(r["trip_distance"] < 0 for r in rows) == 1
    assert sum(
        r["tpep_pickup_datetime"] is not None
        and r["tpep_pickup_datetime"] >= datetime(2024, 2, 1)
        for r in rows
    ) == 1
    assert rows[14] == rows[15]