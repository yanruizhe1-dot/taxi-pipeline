from pathlib import Path

import dlt
from dlt.sources.filesystem import filesystem, read_parquet

root = Path(__file__).resolve().parents[1]
sample_dir = root / "data" / "sample"

files = filesystem(bucket_url=str(sample_dir), file_glob="tiny_trips.parquet")
records = (files | read_parquet()).with_name("tiny_trips")

pipeline = dlt.pipeline(
    pipeline_name="file_smoke",
    destination="duckdb",
    dataset_name="sample_data",
)
print(pipeline.run(records, write_disposition="replace"))