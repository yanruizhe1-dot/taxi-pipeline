from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


class InputError(ValueError):
    """输入文件不符合本项目约定。"""


# 原始 TLC 列名 → 本项目传给 dlt 的列名。dlt 自己也会规范化目标表名。
KNOWN = {
    "VendorID": "vendor_id",
    "tpep_pickup_datetime": "tpep_pickup_datetime",
    "tpep_dropoff_datetime": "tpep_dropoff_datetime",
    "passenger_count": "passenger_count",
    "trip_distance": "trip_distance",
    "RatecodeID": "ratecode_id",
    "store_and_fwd_flag": "store_and_fwd_flag",
    "PULocationID": "pu_location_id",
    "DOLocationID": "do_location_id",
    "payment_type": "payment_type",
    "fare_amount": "fare_amount",
    "extra": "extra",
    "mta_tax": "mta_tax",
    "tip_amount": "tip_amount",
    "tolls_amount": "tolls_amount",
    "improvement_surcharge": "improvement_surcharge",
    "total_amount": "total_amount",
    "congestion_surcharge": "congestion_surcharge",
    "Airport_fee": "airport_fee",
}
REQUIRED = {
    "tpep_pickup_datetime", "tpep_dropoff_datetime",
    "trip_distance", "total_amount",
}
RESERVED = {"source_file", "source_row", "record_key"}


def inspect_input(value: str | Path) -> dict:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    path = path.resolve()
    if not path.exists():
        raise InputError(f"文件不存在：{path}")
    if not path.is_file():
        raise InputError(f"不是普通文件：{path}")
    if path.suffix.lower() != ".parquet":
        raise InputError(f"需要 .parquet 文件：{path}")
    try:
        parquet = pq.ParquetFile(path)
    except Exception as exc:
        raise InputError(f"无法读取 Parquet：{path}；{type(exc).__name__}") from exc

    schema = parquet.schema_arrow
    columns = schema.names
    missing = sorted(REQUIRED - set(columns))
    if missing:
        raise InputError(f"缺少必要列：{', '.join(missing)}")
    if parquet.metadata.num_rows == 0:
        raise InputError("文件没有数据行")

    for name in ("tpep_pickup_datetime", "tpep_dropoff_datetime"):
        if not pa.types.is_timestamp(schema.field(name).type):
            raise InputError(f"{name} 应为 timestamp，实际为 {schema.field(name).type}")
    for name in ("trip_distance", "total_amount"):
        kind = schema.field(name).type
        if not (pa.types.is_integer(kind) or pa.types.is_floating(kind)
                or pa.types.is_decimal(kind)):
            raise InputError(f"{name} 应为数值，实际为 {kind}")

    mapping = {name: KNOWN.get(name, name) for name in columns}
    target_names = [name.casefold() for name in mapping.values()]
    if len(set(target_names)) != len(target_names):
        raise InputError("列映射后出现重名，不能安全入库")
    if RESERVED.intersection(target_names):
        raise InputError("输入文件含有本项目保留的来源字段名")
    return {
        "input": str(path),
        "rows": parquet.metadata.num_rows,
        "columns": columns,
        "mapping": mapping,
        "unknown_columns": [name for name in columns if name not in KNOWN],
    }