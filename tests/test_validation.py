import pyarrow as pa
import pyarrow.parquet as pq
import pytest



def test_missing_file(tmp_path):
    from taxi_pipeline.validation import InputError, inspect_input

    with pytest.raises(InputError, match="不存在"):
        inspect_input(tmp_path / "missing.parquet")



def test_not_a_parquet_file(tmp_path):
    from taxi_pipeline.validation import InputError, inspect_input

    bad = tmp_path / "bad.parquet"
    bad.write_text("not parquet", encoding="utf-8")
    with pytest.raises(InputError, match="无法读取 Parquet"):
        inspect_input(bad)



def test_missing_required_columns(tmp_path):
    from taxi_pipeline.validation import InputError, inspect_input

    bad = tmp_path / "missing_columns.parquet"
    pq.write_table(pa.table({"VendorID": [1]}), bad)
    with pytest.raises(InputError, match="缺少必要列"):
        inspect_input(bad)