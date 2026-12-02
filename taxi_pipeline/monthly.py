import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import time

import dlt
import duckdb

from .reader import iter_mapped_batches
from .validation import InputError, inspect_input


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def save_registry(path, registry):
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(registry, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


def find_duplicate_content_sources(files, source_file, sha256):
    """Return other completed source paths with identical file bytes."""
    return sorted(
        path
        for path, entry in files.items()
        if path != source_file
        and entry.get("status") == "complete"
        and entry.get("sha256") == sha256
    )


def require_duplicate_content_consent(paths, allow_identical_content):
    if paths and not allow_identical_content:
        raise InputError(
            "为避免意外重复计数，本次已停止；若确认有意保留两份，"
            "请重新运行并加入 --allow-identical-content"
        )


def check_rows(db, source_file, expected):
    with duckdb.connect(str(db)) as con:
        row = con.execute("""
            SELECT COUNT(*), COUNT(DISTINCT record_key), COUNT(DISTINCT source_row), MIN(source_row), MAX(source_row)
            FROM taxi_data.raw_trips WHERE source_file = ?
        """, [source_file]).fetchone()
    if row != (expected, expected, expected, 0, expected - 1):
        raise InputError(f"导入结果未通过核对：{row}，预期 {expected} 行；请保留状态排查")
    return row


def main():
    parser = argparse.ArgumentParser(description="单进程多文件导入与登记")
    parser.add_argument("--input", required=True)
    parser.add_argument("--db", required=True)
    parser.add_argument("--pipeline-name", required=True)
    parser.add_argument("--batch-size", type=int, default=5000)
    parser.add_argument(
        "--allow-identical-content",
        action="store_true",
        help="确认有意将字节完全相同的文件作为另一个来源导入",
    )
    parser.add_argument("--simulate-crash-after-load", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    try:
        info = inspect_input(args.input)
        source = Path(info["input"])
        if not source.is_relative_to((root / "data").resolve()):
            raise InputError("输入须位于项目 data/ 目录")
        db = Path(args.db).resolve()
        if db.suffix.lower() != ".duckdb" or not db.is_relative_to((root / "scratch").resolve()):
            raise InputError("数据库须为 scratch/ 目录下的 .duckdb 文件")
        if not re.fullmatch(r"[a-z][a-z0-9_]*", args.pipeline_name):
            raise InputError("pipeline-name 须以小写字母开头，仅含小写字母、数字和下划线")
        if args.batch_size < 1:
            raise InputError("batch-size 须大于 0")
        if args.simulate_crash_after_load and not (
            source.is_relative_to((root / "data" / "sample").resolve())
            and db.name.startswith("recovery_")
        ):
            raise InputError("模拟中断只允许 sample 文件和 recovery_ 开头的测试数据库")
        db.parent.mkdir(parents=True, exist_ok=True)
        source_file = source.relative_to(root).as_posix()
        signature = {"size": source.stat().st_size, "sha256": file_hash(source), "rows": info["rows"]}
        registry_path = db.with_name(db.stem + ".registry.json")
        if registry_path.exists():
            registry = json.loads(registry_path.read_text(encoding="utf-8"))
            if registry.get("version") != 1 or registry.get("pipeline_name") != args.pipeline_name:
                raise InputError("登记文件版本或 pipeline-name 不匹配")
            if not db.exists() and any(x["status"] == "complete" for x in registry["files"].values()):
                raise InputError("已有完成记录，但数据库不见了；请保留登记文件排查")
        else:
            if db.exists():
                raise InputError("数据库已存在但没有多文件登记，请使用新的数据库名")
            registry = {"version": 1, "pipeline_name": args.pipeline_name, "files": {}}
        files = registry["files"]
        old = files.get(source_file)
        if old and any(old.get(k) != v for k, v in signature.items()):
            raise InputError("同一路径的文件内容或大小已变化；停止处理，请调查或另建数据库")
        pending = [k for k, v in files.items() if v["status"] == "started" and k != source_file]
        if pending:
            raise InputError(f"有未完成文件 {pending[0]}；请先用原文件重试")
        if old and old["status"] == "complete":
            check_rows(db, source_file, info["rows"])
            print(f"已完成，跳过: {source_file}；行数与唯一键已核对")
            return 0
        possible_duplicates = find_duplicate_content_sources(
            files, source_file, signature["sha256"]
        )
        if possible_duplicates:
            print(
                "警告：发现与已完成来源内容完全相同的文件；可能重复导入："
                + ", ".join(possible_duplicates),
                file=sys.stderr,
                flush=True,
            )
        require_duplicate_content_consent(
            possible_duplicates, args.allow_identical_content
        )
        entry = {**signature, "status": "started"}
        if possible_duplicates:
            entry["possible_duplicate_content_of"] = possible_duplicates
        files[source_file] = entry
        save_registry(registry_path, registry)

        @dlt.resource(name="raw_trips", primary_key="record_key", write_disposition="merge")
        def raw_trips():
            yield from iter_mapped_batches(source, args.batch_size)

        pipeline = dlt.pipeline(
            pipeline_name=args.pipeline_name,
            destination=dlt.destinations.duckdb(str(db)),
            dataset_name="taxi_data",
            pipelines_dir=str(db.parent / (db.stem + "_monthly_state")),
            progress=dlt.progress.log(log_period=10, dump_system_stats=False),
        )
        print(f"开始处理: {source_file}；源行数: {info['rows']}", flush=True)
        started = time.perf_counter()
        load_info = pipeline.run(raw_trips())
        elapsed = time.perf_counter() - started
        print(load_info, flush=True)
        if load_info.has_failed_jobs:
            raise InputError("dlt 报告失败任务；保留 started 状态")
        check_rows(db, source_file, info["rows"])
        if args.simulate_crash_after_load:
            print("模拟中断：数据已加载并核对，登记仍为 started。", file=sys.stderr)
            return 7
        completed_entry = {
            **signature,
            "status": "complete",
            "last_elapsed_seconds": round(elapsed, 2),
        }
        if possible_duplicates:
            completed_entry["possible_duplicate_content_of"] = possible_duplicates
        files[source_file] = completed_entry
        save_registry(registry_path, registry)
        print(f"完成并登记: {source_file}；行数: {info['rows']}", flush=True)
        return 0
    except InputError as exc:
        print(f"输入或核对错误: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
