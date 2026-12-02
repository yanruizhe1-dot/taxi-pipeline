# NYC Yellow Taxi 数据管道

这是一个使用 **dlt、PyArrow 和 DuckDB** 的本地数据工程练习：检查 TLC 发布的 Parquet 行程文件，分批读取，添加来源信息，导入本地分析数据库，并核对导入结果。

项目包含两条路线：`baseline/` 保存对 dlt 官方流程的复现；`taxi_pipeline/` 是逐步构建的自研导入器、输入校验、多文件登记和质量核对代码。

## 当前已验证结果

- 官方流程的全量基线已导入 2024 年 1 月数据：源和目标各 **2,964,624 行**。一次完整运行记录为 **13,777.81 秒**；只有一轮，不能据此声称优化或给出提速比例。细节见 [`docs/baseline_clean.md`](docs/baseline_clean.md)。
- 自研多文件流程已导入 2024 年 1 月、2 月 Yellow Taxi 数据：每月分别为 **2,964,624**、**3,007,526** 行，目标表合计 **5,972,150 行**。两个月各自的行数、来源键和行号范围均通过核对；细节见 [`docs/multi_real_2024_run.md`](docs/multi_real_2024_run.md)。
- 20 行合成样本用来测试缺失时间、负里程、跨月日期、重复行和未知列等边界，不代表真实 TLC 行程。
- 项目测试：在本地 Python 3.11.9 / dlt 1.31.0 环境运行 `pytest`。完整测试结果：`11 passed`（2026-12-02；本地 Python 3.11.9）。

## 环境

建议使用 Python 3.11。Windows PowerShell 命令均在项目根目录运行：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\.venv\Scripts\python.exe -m pytest -q tests
```

`requirements.lock.txt` 固定了本机验证过的包版本。安装需要能连接 Python 包索引；若网络超时，重试或配置可信镜像即可。

## 快速体验：20 行样本

仓库已包含合成样本 `data/sample/taxi_20.parquet`。先检查输入，再写入一个新的演示数据库：

```powershell
.\.venv\Scripts\python.exe -m taxi_pipeline check --input data/sample/taxi_20.parquet
.\.venv\Scripts\python.exe -u -m taxi_pipeline ingest --input data/sample/taxi_20.parquet --db scratch/taxi_fixture_demo.duckdb --pipeline-name taxi_fixture_demo --batch-size 7
.\.venv\Scripts\python.exe -m taxi_pipeline.verify --input data/sample/taxi_20.parquet --db scratch/taxi_fixture_demo.duckdb --month 2024-01
```

预期导入 20 行，且目标中有 20 个不同 `record_key`。验证会如实报告样本内设计的异常；本项目不因为测试异常而静默删行。演示命令会在本机创建 `scratch/taxi_fixture_demo.duckdb`，该目录已被 Git 忽略。

## 下载真实数据

数据由 [纽约市 TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) 发布。将 Yellow Taxi Parquet 放在 `data/raw/` 后，可用 `check` 查看文件结构；真实原始文件不会随代码上传。文件信息和核验记录见 [`docs/data_inventory.md`](docs/data_inventory.md)。

## 项目结构

```text
baseline/       dlt 官方流程复现与全量基线脚本
data/sample/    小型合成 Parquet 样本
taxi_pipeline/    输入检查、分批读取、导入、登记与核验
tests/          单元测试和样本检查工具
docs/           架构、数据、实验与限制记录
```

## 已知限制

- 多文件来源键按“项目内相对路径 + 行号”生成。相同文件换路径会被视为另一个来源；如果发现与已完成来源**字节完全相同**，程序默认停止，避免意外重复计数。确认有意保留两份时，显式加 `--allow-identical-content` 才会继续并登记关联。它不检测不同文件间的部分重复行。
- 数据库与 JSON 登记簿不是同一个事务；故障演练只覆盖代码中受控的加载后中断场景，不能宣称已证明断电、并发或所有崩溃阶段下的恰好一次处理。
- 原始时间字段没有时区；核验程序使用的 UTC 查询口径不等于已确认纽约本地业务日期。
- 当前记录不是公平性能对照；不要声称有提速百分比。

更详细的架构和实验边界见 [`docs/architecture.md`](docs/architecture.md)、[`docs/reliability.md`](docs/reliability.md) 与 [`docs/multi_real_2024_run.md`](docs/multi_real_2024_run.md)。
