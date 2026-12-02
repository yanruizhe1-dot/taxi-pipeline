import hashlib
from pathlib import Path

import pyarrow.parquet as pq

from .validation import InputError, inspect_input


def iter_mapped_batches(value: str | Path, batch_size: int = 5000):
    if batch_size < 1:
        raise InputError("batch_size 必须大于 0")
    info = inspect_input(value)
    path = Path(info["input"])
    root = Path(__file__).resolve().parents[1]
    data_dir = (root / "data").resolve()
    if not path.is_relative_to(data_dir):
        raise InputError(f"导入文件必须位于项目 data/ 目录：{path}")
    source_file = path.relative_to(root).as_posix()

    parquet = pq.ParquetFile(path)
    source_row = 0
    for batch in parquet.iter_batches(batch_size=batch_size):
        mapped_rows = []
        for row in batch.to_pylist():
            mapped = {info["mapping"][name]: item for name, item in row.items()}
            mapped["source_file"] = source_file
            mapped["source_row"] = source_row
            key_text = f"{source_file}\n{source_row}"
            mapped["record_key"] = hashlib.sha256(key_text.encode("utf-8")).hexdigest()
            mapped_rows.append(mapped)
            source_row += 1
        yield mapped_rows
    if source_row != info["rows"]:
        raise InputError(f"实际读到 {source_row} 行，元数据声称 {info['rows']} 行")