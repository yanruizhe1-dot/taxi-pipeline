import argparse
import json
import sys

from .validation import InputError, inspect_input


def main() -> int:
    parser = argparse.ArgumentParser(description="本地 TLC Parquet → DuckDB 导入练习")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="检查输入文件")
    check.add_argument("--input", required=True)
    ingest = sub.add_parser("ingest", help="导入输入文件")
    ingest.add_argument("--input", required=True)
    ingest.add_argument("--db", required=True, help="scratch/ 下的新数据库路径")
    ingest.add_argument("--pipeline-name", required=True)
    ingest.add_argument("--batch-size", type=int, default=5000)
    args = parser.parse_args()

    try:
        info = inspect_input(args.input)
        if args.command == "check":
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 0
        try:
            from .ingest import run_ingest
        except ModuleNotFoundError as exc:
            if exc.name != "taxi_pipeline.ingest":
                raise
            print("输入文件可读；导入器尚未接入，按 10/29 章节继续。", file=sys.stderr)
            return 3
        run_ingest(args.input, args.db, args.pipeline_name, args.batch_size)
        return 0
    except InputError as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())