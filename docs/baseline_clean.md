# 2024 年 1 月 Yellow Taxi：全新数据库基线记录

> 运行日期：2026-10-30（北京时间）；结果于当日 19:05:53 写入 `scratch/baseline_clean_result.json`。2026-10-31 再次只读核对目标表。

## 输入与运行方式

- 输入：`data/raw/yellow_tripdata_2024-01.parquet`。
- 运行命令：`.\.venv\Scripts\python.exe -u .\baseline\run_clean.py`。
- 脚本：`baseline/run_clean.py`，沿用 dlt 的 `filesystem | read_parquet`，使用 `replace` 写入。每次运行创建独立 pipeline 名和全新的 DuckDB 文件。
- 本次 pipeline 名：`taxi_baseline_clean_20261030_151614`。
- 本次数据库：`scratch/taxi_baseline_clean_20261030_151614.duckdb`，与此前的 `taxi_baseline.duckdb` 分开。
- 环境：Python 3.11.9、dlt 1.31.0、DuckDB 1.5.6、PyArrow 26.0.0；具体依赖见 `requirements.lock.txt`。

## 实测结果

| 核对项 | 实测值 | 依据 |
|---|---:|---|
| 源 Parquet 元数据行数 | 2,964,624 | `baseline_clean_result.json` 中的 `source_rows` |
| 新数据库 `taxi_data.yellow_trips` 行数 | 2,964,624 | 2026-10-31 用 DuckDB 只读查询 `SELECT COUNT(*)` |
| `pipeline.run` 完整调用耗时 | 13,777.81 秒（3 小时 49 分 37.81 秒） | `baseline_clean_result.json` 中的 `elapsed_seconds` |
| dlt 失败任务 | 0 | 脚本只有在 `load_info.has_failed_jobs` 为假时才写出结果 JSON |

源与目标业务行数一致，说明本次完整导入了预期数量的记录。行数相同不能证明所有字段逐项正确，后续仍要进行数据质量检查。

## 时间与进度解释

本次 13,777.81 秒是 `pipeline.run` 从开始到返回的一次实测耗时。昨天等待时终端后来被关闭，但磁盘上保留了脚本运行至结束才写入的结果文件，新数据库也能只读查询到 2,964,624 行；因此不必为了确认完成而再建一个新库。

此前记录的 9 分 40.19 秒只属于中断后恢复的 **load 阶段**，不能与这次完整运行直接比较。本次也只有一轮，计算机负载、等待或其他环境因素未作控制；不要据此写性能优化结论。

## 下一步

10/22 的完整基线与行数核对已完成。按教程从 **10/23：`docs/architecture.md`** 开始，先写清输入、输出和重跑约定，再进入小样本测试。无需重新运行 `baseline/run_clean.py`。
