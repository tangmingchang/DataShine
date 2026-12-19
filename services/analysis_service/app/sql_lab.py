"""SQL 实验室：基于 DuckDB 的只读内存查询引擎。

前端 / MCP 提交 CSV 文本与单条 SQL，服务端注册临时表 `data` 后执行，
返回 {columns, rows, row_count, truncated, elapsed_ms}。
安全策略：
- 仅允许单条语句（扫描引号外的分号）；
- 拒绝写文件 / 挂载数据库等危险关键词（大小写不敏感）；
- 返回行数上限（默认 500）与执行看门狗超时（默认 30s）。
"""
from __future__ import annotations

import io
import re
import threading
import time
from datetime import date, datetime
from typing import Any

import duckdb
import pandas as pd

MAX_ROWS_DEFAULT = 500
MAX_ROWS_LIMIT = 5000
TIMEOUT_SECONDS = 30.0

# 引号外按词匹配即拒绝（只读实验室，禁止任何写 / 挂载 / 导出 / 配置副作用）
_FORBIDDEN_KEYWORDS = re.compile(
    r"\b(COPY|ATTACH|INSTALL|EXPORT|PRAGMA|LOAD|IMPORT|CREATE|DROP|ALTER|"
    r"VACUUM|CHECKPOINT|FORCE|SUMMARY|USE|BEGIN|COMMIT|ROLLBACK)\b",
    re.IGNORECASE,
)

# 表别名提示给前端的固定表名
TABLE_NAME = "data"


class SqlLabError(ValueError):
    """面向用户的可读错误（端点转 422）。"""


def _strip_sql_comments(sql: str) -> str:
    """去掉 -- 行注释与 /* */ 块注释，便于后续扫描。"""
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    return re.sub(r"--[^\n]*", " ", sql)


def _has_multiple_statements(sql: str) -> bool:
    """扫描引号外是否还有分号（结尾的单个分号允许）。"""
    text = sql.strip()
    if text.endswith(";"):
        text = text[:-1]
    in_single = in_double = False
    for ch in text:
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == ";" and not in_single and not in_double:
            return True
    return False


def _jsonable(value: Any) -> Any:
    """把 DuckDB 返回的标量转为 JSON 可序列化值。"""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()
    if hasattr(value, "item"):  # numpy 标量
        try:
            return _jsonable(value.item())
        except Exception:
            pass
    return str(value)


def run_sql_query(csv_text: str, sql: str, max_rows: int = MAX_ROWS_DEFAULT) -> dict[str, Any]:
    """对 CSV 文本执行单条只读 SQL，表名固定为 `data`。"""
    if not csv_text or not str(csv_text).strip():
        raise SqlLabError("CSV 内容为空，无法执行查询")
    if not sql or not str(sql).strip():
        raise SqlLabError("SQL 语句为空")

    text = str(sql).strip()
    if text.endswith(";"):
        text = text[:-1].rstrip()
    if not text:
        raise SqlLabError("SQL 语句为空")

    scanned = _strip_sql_comments(text)
    if _has_multiple_statements(text):
        raise SqlLabError("仅允许单条 SQL 语句")
    match = _FORBIDDEN_KEYWORDS.search(scanned)
    if match:
        raise SqlLabError(f"SQL 实验室仅支持只读查询，禁止使用 {match.group(0).upper()}")

    row_cap = max(1, min(int(max_rows or MAX_ROWS_DEFAULT), MAX_ROWS_LIMIT))

    try:
        frame = pd.read_csv(io.StringIO(str(csv_text)))
    except Exception as exc:
        raise SqlLabError(f"CSV 解析失败：{exc}") from exc
    if frame.empty:
        raise SqlLabError("CSV 没有可读的数据行")

    con = duckdb.connect(":memory:")
    watchdog_fired = False

    def _interrupt() -> None:
        nonlocal watchdog_fired
        watchdog_fired = True
        try:
            con.interrupt()
        except Exception:
            pass

    watchdog = threading.Timer(TIMEOUT_SECONDS, _interrupt)
    started = time.perf_counter()
    try:
        con.register(TABLE_NAME, frame)
        watchdog.start()
        con.execute(text)
        columns = [str(desc[0]) for desc in (con.description or [])]
        fetched = con.fetchall() if columns else []
        elapsed_ms = int((time.perf_counter() - started) * 1000)
    except duckdb.InterruptException as exc:
        raise SqlLabError(f"查询超时（>{TIMEOUT_SECONDS:.0f}s），已中断") from exc
    except (duckdb.Error, Exception) as exc:  # noqa: BLE001 — 统一转为可读错误
        if watchdog_fired:
            raise SqlLabError(f"查询超时（>{TIMEOUT_SECONDS:.0f}s），已中断") from exc
        raise SqlLabError(f"SQL 执行失败：{str(exc).splitlines()[0] if str(exc) else exc}") from exc
    finally:
        watchdog.cancel()
        con.close()

    total = len(fetched)
    truncated = total > row_cap
    rows = [[_jsonable(cell) for cell in row] for row in fetched[:row_cap]]
    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "total_rows": total,
        "truncated": truncated,
        "elapsed_ms": elapsed_ms,
        "table_name": TABLE_NAME,
    }
