import argparse
from datetime import date
from pathlib import Path
import sys

import duckdb
import pyarrow.parquet as pq


def main():
    parser = argparse.ArgumentParser(description="核对一个来源文件的导入结果")
    parser.add_argument("--input", required=True)
    parser.add_argument("--db", required=True)
    parser.add_argument("--month", required=True, help="例如 2024-01")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    source = Path(args.input).resolve()
    db = Path(args.db).resolve()
    if not source.is_file() or not db.is_file():
        raise SystemExit("输入文件或数据库不存在，请检查路径")
    try:
        source_file = source.relative_to(root).as_posix()
        year, month = map(int, args.month.split("-"))
        first = date(year, month, 1)
        next_month = date(year + (month == 12), month % 12 + 1, 1)
    except ValueError as exc:
        raise SystemExit(f"路径或月份无效：{exc}")
    expected = pq.ParquetFile(source).metadata.num_rows
    with duckdb.connect(str(db), read_only=True) as con:
        con.execute("SET TimeZone='UTC'")
        summary = con.execute("""
            SELECT COUNT(*), COUNT(DISTINCT record_key), COUNT(DISTINCT source_row), MIN(source_row), MAX(source_row),
                   COUNT(*) FILTER (WHERE tpep_pickup_datetime IS NULL),
                   COUNT(*) FILTER (WHERE trip_distance < 0),
                   COUNT(*) FILTER (WHERE tpep_pickup_datetime IS NOT NULL AND
                       (CAST(tpep_pickup_datetime AS DATE) < ? OR
                        CAST(tpep_pickup_datetime AS DATE) >= ?))
            FROM taxi_data.raw_trips WHERE source_file = ?
        """, [first, next_month, source_file]).fetchone()
        days = con.execute("""
            SELECT CAST(tpep_pickup_datetime AS DATE) AS day, COUNT(*) AS n
            FROM taxi_data.raw_trips WHERE source_file = ?
            GROUP BY day ORDER BY day NULLS FIRST
        """, [source_file]).fetchall()
        bounds = con.execute("""
            SELECT MIN(tpep_pickup_datetime), MAX(tpep_pickup_datetime)
            FROM taxi_data.raw_trips WHERE source_file = ?
        """, [source_file]).fetchone()
    rows, keys, row_numbers, minimum, maximum, missing, negative, outside = summary
    print(f"来源: {source_file}")
    print(f"源文件数: 1；源行数: {expected}；目标行数: {rows}；不同键数: {keys}")
    print(f"不同来源行号数: {row_numbers}；范围: {minimum} 至 {maximum}")
    print(f"最早/最晚上车时间: {bounds[0]} / {bounds[1]}")
    print(f"空上车时间: {missing}；负里程: {negative}；超出 {args.month}: {outside}")
    print("按上车日期计数（None 表示空值）:")
    for day, count in days:
        print(f"  {day}: {count}")
    if rows != expected or keys != expected or row_numbers != expected or minimum != 0 or maximum != expected - 1:
        print("核对失败：行数、唯一键或行号范围不符合预期", file=sys.stderr)
        return 2
    print("核对通过：行数、唯一键和行号范围一致；异常已报告并保留。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())