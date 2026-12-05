"""NavBoard 虚拟数据运行的轻量适配层（由 sitecustomize.py 触发）。

只在 NAVBOARD_DEMO=1 时生效。作用：
  1. 把项目代码里写死的 MySQL 连接串重定向到 demo/data/strategy_demo.db（SQLite）；
  2. 把少量 MySQL 方言翻译成 SQLite 方言，三个项目的源码一行都不用改。
"""
from __future__ import annotations

import os
import re

_APPLIED = False


def apply() -> None:
    global _APPLIED
    if _APPLIED or os.getenv("NAVBOARD_DEMO") != "1":
        return
    _APPLIED = True

    import sqlalchemy as sa
    from sqlalchemy.engine import Connection

    _DEMO_DB = os.environ.get(
        "NAVBOARD_DEMO_DB",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "strategy_demo.db"),
    )
    _SQLITE_URL = "sqlite:///" + _DEMO_DB

    _UPSERT_RE = re.compile(r"\bON\s+DUPLICATE\s+KEY\s+UPDATE\b.*", re.I | re.S)

    def _translate(sql: str) -> str:
        if _UPSERT_RE.search(sql):
            sql = _UPSERT_RE.sub("", sql).rstrip().rstrip(";")
            sql = re.sub(r"^\s*INSERT\s+INTO\b", "INSERT OR REPLACE INTO", sql, flags=re.I)
        sql = re.sub(
            r"DATE_FORMAT\s*\(\s*trade_date\s*,\s*'%Y-%m-%d'\s*\)",
            "strftime('%Y-%m-%d', trade_date)",
            sql,
            flags=re.I,
        )
        # util.returns.ensure_table 的 MySQL DDL 兜底翻译
        sql = re.sub(r"\bENGINE\s*=\s*InnoDB\b[^;]*", "", sql, flags=re.I)
        sql = re.sub(r"\bDEFAULT\s+CHARSET\s*=\s*utf8mb4\b[^;]*", "", sql, flags=re.I)
        sql = re.sub(r"\bCOMMENT\s+'[^']*'", "", sql, flags=re.I)
        sql = re.sub(r",\s*KEY\s+\w+\s*\([^)]*\)", "", sql, flags=re.I)
        return sql

    _orig_create_engine = sa.create_engine

    def _create_engine(url, *args, **kwargs):
        if isinstance(url, str) and url.startswith("mysql+pymysql://"):
            url = _SQLITE_URL
        return _orig_create_engine(url, *args, **kwargs)

    sa.create_engine = _create_engine

    _orig_text = sa.text

    def _text(clause, *args, **kwargs):
        if isinstance(clause, str):
            clause = _translate(clause)
        return _orig_text(clause, *args, **kwargs)

    sa.text = _text

    _orig_exec_driver_sql = Connection.exec_driver_sql

    def _exec_driver_sql(self, statement, parameters=None, *multiparams, **params):
        if isinstance(statement, str):
            statement = _translate(statement).replace("%s", "?")
        return _orig_exec_driver_sql(self, statement, parameters, *multiparams, **params)

    Connection.exec_driver_sql = _exec_driver_sql
