"""NavBoard 数据更新服务（壳阶段实现）。

对应原 nav_board_data_service_latest 的 ETL 职责，但在无状态托管环境下：
  - 数据来自随包发布的干净快照 data/strategy_snapshot.db（InvestOs 真实策略回测产物）；
  - "更新"= 用快照重建线上库 + 记录一次更新历史（幂等、可逆、零外部依赖）；
  - 真实数据接入时，只需把 rebuild() 换成调用真实 ETL，对外接口不变。

对外函数（供 adminapp 路由调用）：
  get_status()   -> dict  当前数据状态
  rebuild()      -> dict  触发重建，返回结果
  get_history()  -> list  最近更新记录
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / "data"
DB_PATH = DATA_DIR / "strategy_demo.db"
SNAPSHOT_PATH = DATA_DIR / "strategy_snapshot.db"
HISTORY_PATH = DATA_DIR / "updater_history.json"
MAX_HISTORY = 50

TABLES = (
    "strategy_main",
    "strategy_nav",
    "strategy_rebalance",
    "strategy_position",
    "instrument_ret",
)

# pinned in-process lock 兜底：同一进程内并发更新排队（gunicorn 单 worker）
import threading  # noqa: E402

_LOCK = threading.Lock()


def _connect(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(str(path), timeout=30)
    con.execute("PRAGMA busy_timeout=30000")
    return con


def _counts(con: sqlite3.Connection) -> dict[str, int]:
    out = {}
    for t in TABLES:
        try:
            out[t] = int(con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
        except sqlite3.Error:
            out[t] = 0
    return out


def _nav_range(con: sqlite3.Connection) -> tuple[str, str]:
    try:
        row = con.execute(
            "SELECT MIN(trade_date), MAX(trade_date) FROM strategy_nav"
        ).fetchone()
        return (row[0] or "-", row[1] or "-")
    except sqlite3.Error:
        return ("-", "-")


def get_status() -> dict:
    """返回当前数据状态，供前端展示。"""
    with _connect(DB_PATH) as con:
        counts = _counts(con)
        nav_min, nav_max = _nav_range(con)
    snapshot_exists = SNAPSHOT_PATH.exists()
    return {
        "source": "LIVE · InvestOs 真实策略回测",
        "db_path": str(DB_PATH),
        "db_size": DB_PATH.stat().st_size if DB_PATH.exists() else 0,
        "snapshot_ready": snapshot_exists,
        "counts": counts,
        "nav_range": {"start": nav_min, "end": nav_max},
        "last_update": _read_history()[-1]["time"] if _read_history() else None,
        "engine_dialect": "sqlite",
    }


def _read_history() -> list[dict]:
    if not HISTORY_PATH.exists():
        return []
    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def _append_history(record: dict) -> None:
    records = _read_history()
    records.append(record)
    records = records[-MAX_HISTORY:]
    HISTORY_PATH.write_text(
        json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def get_history() -> list[dict]:
    records = _read_history()
    return list(reversed(records))  # 最新在前


def rebuild(trigger: str = "manual") -> dict:
    """用干净快照重建线上库，并记录一次更新。"""
    if not SNAPSHOT_PATH.exists():
        return {"success": False, "message": "干净快照缺失，无法重建", "data": None}

    with _LOCK:
        started = datetime.now()
        before = {}
        try:
            with _connect(DB_PATH) as con:
                before = _counts(con)
        except sqlite3.Error:
            before = {}

        # 覆盖式重建：先备份当前库以便失败回滚
        backup = DATA_DIR / "strategy_demo.prev.db"
        if DB_PATH.exists():
            shutil.copy2(DB_PATH, backup)

        try:
            shutil.copy2(SNAPSHOT_PATH, DB_PATH)
            # 清掉 WAL/SHM 残留，避免旧连接缓存干扰
            for suffix in ("-wal", "-shm"):
                p = Path(str(DB_PATH) + suffix)
                if p.exists():
                    p.unlink()
            with _connect(DB_PATH) as con:
                after = _counts(con)
                nav_min, nav_max = _nav_range(con)
            ok = True
            message = "数据已从干净快照重建（幂等，数据与初始一致）"
        except Exception as exc:  # noqa: BLE001
            ok = False
            message = f"重建失败：{exc}"
            if backup.exists():
                shutil.copy2(backup, DB_PATH)
            after = before
            nav_min = nav_max = "-"

        finished = datetime.now()
        record = {
            "time": finished.strftime("%Y-%m-%d %H:%M:%S"),
            "trigger": trigger,
            "success": ok,
            "message": message,
            "duration_ms": int((finished - started).total_seconds() * 1000),
            "nav_rows_before": before.get("strategy_nav", 0),
            "nav_rows_after": after.get("strategy_nav", 0),
            "nav_range": f"{nav_min} ~ {nav_max}",
        }
        _append_history(record)
        return {"success": ok, "message": message, "data": record}


if __name__ == "__main__":
    print(json.dumps(get_status(), ensure_ascii=False, indent=2))
