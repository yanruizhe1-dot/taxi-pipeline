from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time

import dlt

from .reader import iter_mapped_batches
from .validation import InputError, inspect_input


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def save_json(path: Path, value: dict) -> None:
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


def run_ingest(input_value: str, db_value: str, pipeline_name: str, batch_size: int) -> None:
    root = Path(__file__).resolve().parents[1]
    info = inspect_input(input_value)
    source = Path(info["input"])
    if not source.is_relative_to((root / "data").resolve()):
        raise InputError("导入文件必须位于项目 data/ 目录")
    if batch_size < 1:
        raise InputError("batch_size 必须大于 0")
    if not re.fullmatch(r"[a-z][a-z0-9_]*", pipeline_name):
        raise InputError("pipeline-name 只用小写字母、数字、下划线，且以字母开头")
    if pipeline_name == "taxi_baseline":
        raise InputError("taxi_baseline 是已有基线名，请换新名字")

    db = Path(db_value).expanduser()
    if not db.is_absolute():
        db = Path.cwd() / db
    db = db.resolve()
    if db.suffix.lower() != ".duckdb":
        raise InputError("--db 路径必须以 .duckdb 结尾")
    if not db.is_relative_to((root / "scratch").resolve()):
        raise InputError("--db 必须放在项目 scratch/ 目录；旧基线数据库受保护")
    db.parent.mkdir(parents=True, exist_ok=True)

    source_file = source.relative_to(root).as_posix()
    fingerprint = sha256_file(source)
    manifest_path = db.with_name(db.stem + ".manifest.json")
    expected = {
        "source_file": source_file,
        "sha256": fingerprint,
        "pipeline_name": pipeline_name,
    }
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text(encoding="utf-8"))
        if any(old.get(name) != value for name, value in expected.items()):
            raise InputError("目标库的来源登记与本次文件/哈希/管道名不符；请用新的 --db 和 --pipeline-name")
    else:
        if db.exists():
            raise InputError("目标数据库已存在但没有来源登记；请换新的 --db 和 --pipeline-name")
        save_json(manifest_path, expected)  # 先登记再加载，中断后仍能检查文件有无变化

    @dlt.resource(name="raw_trips", primary_key="record_key", write_disposition="merge")
    def raw_trips():
        yield from iter_mapped_batches(source, batch_size)

    pipeline = dlt.pipeline(
        pipeline_name=pipeline_name,
        destination=dlt.destinations.duckdb(str(db)),
        dataset_name="taxi_data",
        pipelines_dir=str(db.parent / (db.stem + "_dlt_state")),
        progress=dlt.progress.log(log_period=10, dump_system_stats=False),
    )
    print(f"开始导入：{source_file}，{info['rows']} 行", flush=True)
    print(f"数据库：{db}", flush=True)
    started = time.perf_counter()
    load_info = pipeline.run(raw_trips())
    elapsed = time.perf_counter() - started
    print(load_info, flush=True)
    if load_info.has_failed_jobs:
        raise RuntimeError("dlt 有失败任务；这次不能记为成功")
    save_json(manifest_path, {
        **expected,
        "dlt_loaded_unverified": True,
        "last_elapsed_seconds": round(elapsed, 2),
        "last_completed_utc": datetime.now(timezone.utc).isoformat(),
    })
    print(f"dlt 已加载，用时 {elapsed:.2f} 秒；还需按教程核对业务表行数。", flush=True)