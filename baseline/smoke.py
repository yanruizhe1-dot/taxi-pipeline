import dlt

pipeline = dlt.pipeline(
    pipeline_name="dlt_smoke",
    destination="duckdb",
    dataset_name="smoke_data",
)
info = pipeline.run(
    [{"id": 1, "message": "hello"}],
    table_name="hello",
    write_disposition="replace",
)
print(info)