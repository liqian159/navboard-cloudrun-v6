import os
from typing import Any

import pandas as pd
from sqlalchemy import create_engine, text


def get_engine():
    """
    构造 MySQL 连接。

    本机开发默认：
        127.0.0.1:3307

    Docker Compose 内部推荐：
        DB_HOST=mysql
        DB_PORT=3306
    """
    db_user = os.getenv("DB_USER", "root")
    db_password = os.getenv("DB_PASSWORD", "123456")
    db_host = os.getenv("DB_HOST", "127.0.0.1")
    db_port = os.getenv("DB_PORT", "3307")
    db_name = os.getenv("DB_NAME", "strategy_db")

    url = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}?charset=utf8mb4"
    return create_engine(url, pool_pre_ping=True)


def pct_format(x):
    if pd.isna(x):
        return None
    return f"{float(x) * 100:.2f}%"


def to_float_or_none(x):
    if x is None or x == "":
        return None
    return float(x)


def to_int_or_default(x, default=0):
    if x is None or x == "":
        return default
    return int(x)


def get_strategies() -> list[dict]:
    engine = get_engine()

    main_df = pd.read_sql(
        """
        SELECT
            strategy_id,
            strategy_name,
            strategy_desc,
            icon,
            color,
            status_color,
            frequency,
            status,
            latest,
            ann,
            dd,
            vol,
            is_active,
            sort_order
        FROM strategy_main
        ORDER BY sort_order, strategy_id
        """,
        engine,
    )

    nav_stat_df = pd.read_sql(
        """
        SELECT
            strategy_id,
            COUNT(*) AS nav_count,
            MAX(trade_date) AS last_nav_date
        FROM strategy_nav
        GROUP BY strategy_id
        """,
        engine,
    )

    nav_stat_map = {
        row["strategy_id"]: {
            "nav_count": int(row["nav_count"]),
            "last_nav_date": str(row["last_nav_date"])[:10] if pd.notna(row["last_nav_date"]) else None,
        }
        for _, row in nav_stat_df.iterrows()
    }

    strategies = []

    for _, item in main_df.iterrows():
        stat = nav_stat_map.get(item["strategy_id"], {"nav_count": 0, "last_nav_date": None})

        strategies.append(
            {
                "strategy_id": item["strategy_id"],
                "strategy_name": item["strategy_name"],
                "strategy_desc": item["strategy_desc"],
                "icon": item["icon"],
                "color": item["color"],
                "status_color": item["status_color"],
                "frequency": item["frequency"],
                "status": item["status"],
                "latest": float(item["latest"]) if pd.notna(item["latest"]) else None,
                "ann": float(item["ann"]) if pd.notna(item["ann"]) else None,
                "dd": float(item["dd"]) if pd.notna(item["dd"]) else None,
                "vol": float(item["vol"]) if pd.notna(item["vol"]) else None,
                "ann_text": pct_format(item["ann"]),
                "dd_text": pct_format(item["dd"]),
                "vol_text": pct_format(item["vol"]),
                "is_active": int(item["is_active"]) if pd.notna(item["is_active"]) else 1,
                "sort_order": int(item["sort_order"]) if pd.notna(item["sort_order"]) else 0,
                "nav_count": stat["nav_count"],
                "last_nav_date": stat["last_nav_date"],
            }
        )

    return strategies


def get_strategy(strategy_id: str) -> dict | None:
    strategies = get_strategies()
    for item in strategies:
        if item["strategy_id"] == strategy_id:
            return item
    return None


def create_strategy(payload: dict[str, Any]) -> None:
    engine = get_engine()

    sql = text(
        """
        INSERT INTO strategy_main
        (
            strategy_id,
            strategy_name,
            strategy_desc,
            icon,
            color,
            status_color,
            frequency,
            status,
            latest,
            ann,
            dd,
            vol,
            is_active,
            sort_order
        )
        VALUES
        (
            :strategy_id,
            :strategy_name,
            :strategy_desc,
            :icon,
            :color,
            :status_color,
            :frequency,
            :status,
            :latest,
            :ann,
            :dd,
            :vol,
            :is_active,
            :sort_order
        )
        """
    )

    params = {
        "strategy_id": payload.get("strategy_id"),
        "strategy_name": payload.get("strategy_name"),
        "strategy_desc": payload.get("strategy_desc"),
        "icon": payload.get("icon"),
        "color": payload.get("color"),
        "status_color": payload.get("status_color", "green"),
        "frequency": payload.get("frequency", "日频"),
        "status": payload.get("status", "运行中"),
        "latest": to_float_or_none(payload.get("latest")),
        "ann": to_float_or_none(payload.get("ann")),
        "dd": to_float_or_none(payload.get("dd")),
        "vol": to_float_or_none(payload.get("vol")),
        "is_active": to_int_or_default(payload.get("is_active"), 1),
        "sort_order": to_int_or_default(payload.get("sort_order"), 0),
    }

    with engine.begin() as conn:
        conn.execute(sql, params)


def update_strategy(strategy_id: str, payload: dict[str, Any]) -> None:
    engine = get_engine()

    sql = text(
        """
        UPDATE strategy_main
        SET
            strategy_name = :strategy_name,
            strategy_desc = :strategy_desc,
            icon = :icon,
            color = :color,
            status_color = :status_color,
            frequency = :frequency,
            status = :status,
            latest = :latest,
            ann = :ann,
            dd = :dd,
            vol = :vol,
            is_active = :is_active,
            sort_order = :sort_order
        WHERE strategy_id = :strategy_id
        """
    )

    params = {
        "strategy_id": strategy_id,
        "strategy_name": payload.get("strategy_name"),
        "strategy_desc": payload.get("strategy_desc"),
        "icon": payload.get("icon"),
        "color": payload.get("color"),
        "status_color": payload.get("status_color", "green"),
        "frequency": payload.get("frequency", "日频"),
        "status": payload.get("status", "运行中"),
        "latest": to_float_or_none(payload.get("latest")),
        "ann": to_float_or_none(payload.get("ann")),
        "dd": to_float_or_none(payload.get("dd")),
        "vol": to_float_or_none(payload.get("vol")),
        "is_active": to_int_or_default(payload.get("is_active"), 1),
        "sort_order": to_int_or_default(payload.get("sort_order"), 0),
    }

    with engine.begin() as conn:
        conn.execute(sql, params)


def delete_strategy(strategy_id: str) -> None:
    """
    默认软删除，不物理删除。
    """
    engine = get_engine()

    with engine.begin() as conn:
        conn.execute(
            text(
                """
                UPDATE strategy_main
                SET is_active = 0
                WHERE strategy_id = :strategy_id
                """
            ),
            {"strategy_id": strategy_id},
        )


def get_nav_rows(
    strategy_id: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    keyword: str | None = None,
    order: str = "desc",
    limit: int = 500,
) -> list[dict]:
    engine = get_engine()

    where_clauses = []
    params = {}

    if strategy_id:
        where_clauses.append("strategy_id = :strategy_id")
        params["strategy_id"] = strategy_id

    if start_date:
        where_clauses.append("trade_date >= :start_date")
        params["start_date"] = start_date

    if end_date:
        where_clauses.append("trade_date <= :end_date")
        params["end_date"] = end_date

    if keyword:
        where_clauses.append("DATE_FORMAT(trade_date, '%Y-%m-%d') LIKE :keyword")
        params["keyword"] = f"%{keyword}%"

    where_sql = ""
    if where_clauses:
        where_sql = "WHERE " + " AND ".join(where_clauses)

    order_sql = "ASC" if order == "asc" else "DESC"
    # 日收益必须基于全量历史、按 strategy_id 分区计算，再做过滤和分页
    cte_where = "WHERE strategy_id = :strategy_id" if strategy_id else ""

    sql = text(
        f"""
        WITH nav_with_prev AS (
            SELECT
                strategy_id,
                trade_date,
                nav,
                LAG(nav) OVER (
                    PARTITION BY strategy_id ORDER BY trade_date
                ) AS prev_nav
            FROM strategy_nav
            {cte_where}
        )
        SELECT
            strategy_id,
            trade_date,
            nav,
            CASE
                WHEN prev_nav IS NULL OR prev_nav = 0 THEN 0.0
                ELSE nav / prev_nav - 1
            END AS daily_ret
        FROM nav_with_prev
        {where_sql}
        ORDER BY trade_date {order_sql}
        LIMIT {max(1, min(int(limit), 20000))}
        """
    )

    df = pd.read_sql(sql, engine, params=params)

    if len(df) == 0:
        return []

    rows = []
    for _, row in df.iterrows():
        rows.append(
            {
                "strategy_id": row["strategy_id"],
                "trade_date": str(row["trade_date"])[:10],
                "nav": round(float(row["nav"]), 4),
                "daily_ret": round(float(row["daily_ret"]), 6),
            }
        )

    return rows


def get_dashboard_stats() -> dict:
    strategies = get_strategies()

    active = [x for x in strategies if int(x["is_active"]) == 1]
    return {
        "total_count": len(strategies),
        "active_count": len(active),
        # 已隐藏（软删除）的策略不算运行中
        "running_count": len([x for x in active if x["status"] == "运行中"]),
        "nav_count": sum(int(x.get("nav_count") or 0) for x in strategies),
    }
