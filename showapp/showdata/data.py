import os
import time

import pandas as pd
from sqlalchemy import create_engine

# 夏普比率用的无风险利率（业务口径，集中在这里，别散落在计算函数里）
RISK_FREE_RATE = float(os.getenv("RISK_FREE_RATE", "0.018"))


class ret_class:
    def __init__(self):
        pass

    @staticmethod
    def ret_compared(df):
        """
        计算年度收益和月度收益。

        输入：
            df：策略收益数据，至少需要包含：
                trade_date：交易日期
                ret：每日收益率

        返回：
            year_ret：每年收益率
            year_month_ret：每年每月收益率
        """
        df = df.copy()
        df = df.sort_values("trade_date")
        df["trade_date"] = df["trade_date"].apply(lambda x: str(x)[:10])
        df["year"] = df["trade_date"].apply(lambda x: str(x)[:4])
        df["month"] = df["trade_date"].apply(lambda x: str(x)[5:7])

        year_ret = df.groupby("year")["ret"].apply(lambda x: (x + 1).prod() - 1)
        year_month_ret = df.groupby(["year", "month"])["ret"].apply(lambda x: (x + 1).prod() - 1)

        return year_ret, year_month_ret

    @staticmethod
    def cal_ret(begin_date, end_date, df):
        """
        计算指定时间区间内的绩效指标。
        """
        tmp = df.copy()
        tmp["trade_date"] = tmp["trade_date"].apply(lambda x: str(x)[:10])
        tmp = tmp.query("trade_date >= @begin_date and trade_date <= @end_date").copy()

        if len(tmp) < 2:
            empty = pd.DataFrame(columns=["trade_date", "pnl", "max_drawdown"])
            return 0.0, 0.0, 0.0, 0.0, empty

        # 保持你原来的逻辑：区间内去掉第一行，再计算累计净值
        tmp = tmp.iloc[1:].copy()
        tmp["pnl"] = (tmp["ret"] + 1).cumprod()
        tmp["historical_max"] = tmp["pnl"].cummax()
        tmp["max_drawdown"] = tmp["pnl"] / tmp["historical_max"] - 1

        max_drawdown = tmp["max_drawdown"].min()
        pnl = list(tmp["pnl"])[-1]
        cum_ret = pnl - 1
        annual_ret = pnl ** (252 / len(tmp)) - 1

        tmp["pnl"] = tmp["pnl"] - 1

        ret_std = tmp["ret"].std() * (252 ** 0.5)
        shapre = 0.0 if ret_std == 0 or pd.isna(ret_std) else (annual_ret - RISK_FREE_RATE) / ret_std

        pnl_max_drawdown_df = tmp[["trade_date", "pnl", "max_drawdown"]]

        return cum_ret, max_drawdown, annual_ret, shapre, pnl_max_drawdown_df

    @staticmethod
    def date_deal(date, type, first_date=None):
        """
        根据当前日期和时间区间类型，计算起始日期。
        """
        date = pd.to_datetime(date)

        if type == "近1月":
            begin_date = date - pd.DateOffset(months=1)
        elif type == "近3月":
            begin_date = date - pd.DateOffset(months=3)
        elif type == "近6月":
            begin_date = date - pd.DateOffset(months=6)
        elif type == "近1年":
            begin_date = date - pd.DateOffset(years=1)
        elif type == "近2年":
            begin_date = date - pd.DateOffset(years=2)
        elif type == "近3年":
            begin_date = date - pd.DateOffset(years=3)
        elif type == "近5年":
            begin_date = date - pd.DateOffset(years=5)
        elif type == "今年来":
            begin_date = pd.to_datetime(f"{date.year}-01-01")
        elif type == "实盘来":
            begin_date = pd.to_datetime(first_date)
        else:
            begin_date = pd.to_datetime(first_date)

        return str(begin_date)[:10]


def pct_format(x):
    """
    MySQL 里 ann/dd/vol 存小数：
    0.1235  -> 12.35%
    -0.0642 -> -6.42%
    """
    if pd.isna(x):
        return None
    return f"{float(x) * 100:.2f}%"


def format_pct(x):
    if pd.isna(x):
        return "-"
    return f"{float(x) * 100:.2f}%"


def serialize_year_ret(year_ret):
    return [
        {
            "year": str(year),
            "ret": round(float(ret), 6),
            "retText": format_pct(float(ret)),
        }
        for year, ret in year_ret.items()
    ]


def serialize_year_month_ret(year_month_ret):
    data = []
    for (year, month), ret in year_month_ret.items():
        data.append(
            {
                "year": str(year),
                "month": str(month),
                "ret": round(float(ret), 6),
                "retText": format_pct(float(ret)),
            }
        )
    return data


def serialize_pnl_drawdown(df):
    if df is None or len(df) == 0:
        return []

    return [
        {
            "date": str(row["trade_date"])[:10],
            "pnl": round(float(row["pnl"]), 6),
            "maxDrawdown": round(float(row["max_drawdown"]), 6),
        }
        for _, row in df.iterrows()
    ]


def UIShow(df):
    """
    给前端 UI 页面准备数据的总入口。

    输入：
        df：策略每日收益数据，至少包含：
            trade_date：交易日期
            ret：每日收益率

    返回：
        ret_d：
            静态展示数据，包括年度收益和月度收益

        type_d：
            动态区间展示数据，包括近1月、近3月、近6月、近1年等区间的绩效指标
    """
    df = df.copy()
    df["trade_date"] = df["trade_date"].apply(lambda x: str(x)[:10])
    df = df.sort_values("trade_date")

    first_date = df["trade_date"].iloc[0]
    end_date = df["trade_date"].iloc[-1]

    ret_d = {}
    year_ret, year_month_ret = ret_class.ret_compared(df)
    ret_d["year_ret"] = year_ret
    ret_d["year_month_ret"] = year_month_ret

    types = ["近1月", "近3月", "近6月", "近1年", "近2年", "近3年", "近5年", "今年来", "实盘来"]
    type_d = {}

    for type_ in types:
        begin_date = ret_class.date_deal(date=end_date, type=type_, first_date=first_date)

        cum_ret, max_drawdown, annual_ret, shapre, pnl_max_drawdown_df = ret_class.cal_ret(
            begin_date=begin_date,
            end_date=end_date,
            df=df,
        )

        type_d[type_] = {
            "begin_date": begin_date,
            "end_date": end_date,
            "cum_ret": cum_ret,
            "max_drawdown": max_drawdown,
            "annual_ret": annual_ret,
            "shapre": shapre,
            "pnl_max_drawdown": pnl_max_drawdown_df,
        }

    return ret_d, type_d


def UIShow_for_frontend(df):
    """
    把 UIShow 的 pandas 结果转成前端可 JSON 序列化的结构。
    """
    ret_d, type_d = UIShow(df)

    period_metrics = {}
    for period, metric in type_d.items():
        period_metrics[period] = {
            "beginDate": metric["begin_date"],
            "endDate": metric["end_date"],
            "cumRet": round(float(metric["cum_ret"]), 6),
            "cumRetText": format_pct(metric["cum_ret"]),
            "maxDrawdown": round(float(metric["max_drawdown"]), 6),
            "maxDrawdownText": format_pct(metric["max_drawdown"]),
            "annualRet": round(float(metric["annual_ret"]), 6),
            "annualRetText": format_pct(metric["annual_ret"]),
            "sharpe": round(float(metric["shapre"]), 2),
            "pnlMaxDrawdown": serialize_pnl_drawdown(metric["pnl_max_drawdown"]),
        }

    return {
        "yearRet": serialize_year_ret(ret_d["year_ret"]),
        "yearMonthRet": serialize_year_month_ret(ret_d["year_month_ret"]),
        "periodMetrics": period_metrics,
    }


def nav_rows_to_ret_df(nav_rows):
    """
    从库里的事实序列取 (trade_date, ret)。

    日收益直接用 strategy_nav.daily_ret（计算链路已经算好并落库的），
    不再由净值反推——避免净值 6 位小数舍入带来的口径漂移。
    """
    if len(nav_rows) == 0:
        return pd.DataFrame(columns=["trade_date", "ret"])

    df = pd.DataFrame({
        "trade_date": nav_rows["trade_date"].apply(lambda x: str(x)[:10]),
        "ret": pd.to_numeric(nav_rows["daily_ret"], errors="coerce").fillna(0.0),
    })
    return df.sort_values("trade_date").reset_index(drop=True)


def get_engine():
    """
    构造 MySQL 连接。

    默认连接：
        mysql+pymysql://root:123456@127.0.0.1:3307/strategy_db?charset=utf8mb4

    如果放进 Docker 容器：
        - Mac/Windows Docker Desktop 访问宿主机 MySQL，建议 DB_HOST=host.docker.internal
        - Docker Compose 内部访问 MySQL，建议 DB_HOST=你的 mysql 服务名，例如 strategy_mysql
    """
    db_user = os.getenv("DB_USER", "root")
    db_password = os.getenv("DB_PASSWORD", "123456")
    db_host = os.getenv("DB_HOST", "127.0.0.1")
    db_port = os.getenv("DB_PORT", "3307")
    db_name = os.getenv("DB_NAME", "strategy_db")

    url = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}?charset=utf8mb4"

    return create_engine(url, pool_pre_ping=True)


_CACHE_TTL_SECONDS = 60
_PRODUCTS_CACHE = {"signature": None, "products": None, "cached_at": 0.0}


def _data_signature(engine) -> tuple:
    """
    轻量判断策略主表 / 净值表是否变化。
    只有策略数据会持续更新，数据没变时直接复用上次的计算结果。
    """
    row = pd.read_sql(
        """
        SELECT
            (SELECT COUNT(*) FROM strategy_main) AS main_rows,
            (SELECT MAX(updated_at) FROM strategy_main) AS main_updated,
            (SELECT COUNT(*) FROM strategy_nav) AS nav_rows,
            (SELECT MAX(updated_at) FROM strategy_nav) AS nav_updated
        """,
        engine,
    ).iloc[0]
    return tuple(str(value) for value in row)


def build_products() -> list[dict]:
    """
    从 MySQL 读取 strategy_main 和 strategy_nav，
    输出给前端使用的 products 数据结构。
    """
    engine = get_engine()
    signature = _data_signature(engine)
    cache = _PRODUCTS_CACHE

    if (
        cache["products"] is not None
        and cache["signature"] == signature
        and time.time() - cache["cached_at"] < _CACHE_TTL_SECONDS
    ):
        return cache["products"]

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
            vol
        FROM strategy_main
        WHERE is_active = 1
        ORDER BY sort_order, strategy_id
        """,
        engine,
    )

    nav_df = pd.read_sql(
        """
        SELECT
            strategy_id,
            trade_date,
            nav,
            daily_ret
        FROM strategy_nav
        ORDER BY strategy_id, trade_date
        """,
        engine,
    )

    products = []

    for _, item in main_df.iterrows():
        strategy_id = item["strategy_id"]
        sub_nav = nav_df[nav_df["strategy_id"] == strategy_id].copy()

        nav_data = [
            {
                "date": str(row["trade_date"])[:10],
                "nav": round(float(row["nav"]), 4),
            }
            for _, row in sub_nav.iterrows()
        ]

        ret_df = nav_rows_to_ret_df(sub_nav)

        if len(ret_df) > 0:
            ui_show = UIShow_for_frontend(ret_df)
        else:
            ui_show = {
                "yearRet": [],
                "yearMonthRet": [],
                "periodMetrics": {},
            }

        products.append(
            {
                "id": item["strategy_id"],
                "name": item["strategy_name"],
                "desc": item["strategy_desc"],
                "icon": item["icon"],
                "color": item["color"],
                "statusColor": item["status_color"],
                "frequency": item["frequency"],
                "status": item["status"],
                "latest": f"{float(item['latest']):.4f}" if pd.notna(item["latest"]) else None,
                "ann": pct_format(item["ann"]),
                "dd": pct_format(item["dd"]),
                "vol": pct_format(item["vol"]),
                "navData": nav_data,
                "uiShow": ui_show,
            }
        )

    cache["signature"] = signature
    cache["products"] = products
    cache["cached_at"] = time.time()
    return products
