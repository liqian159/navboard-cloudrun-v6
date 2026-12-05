"""NavBoard 单端口发布入口。

路由：
  /            → 展示看板（原 nav_board_show :5006）
  /admin       → 管理后台（原 nav_board_admin_backend :5007，API 在 /admin/api/*）

数据来自随包发布的 SQLite 库 data/strategy_demo.db（InvestOs 真实策略回测产物），不依赖 Docker/MySQL。
"""
from __future__ import annotations

import os

os.environ.setdefault("NAVBOARD_DEMO", "1")

import demo_compat  # noqa: E402

demo_compat.apply()

from flask import Flask  # noqa: E402
from werkzeug.middleware.dispatcher import DispatcherMiddleware  # noqa: E402

from adminapp.app import app as admin_app  # noqa: E402
from showapp.app import app as show_app  # noqa: E402
from updaterapp.app import app as updater_app  # noqa: E402

# 展示看板放在根路径（分享链接直接打开看板）；后台挂在 /admin；数据更新挂在 /updater
# 后台与数据更新共享登录态（相同 secret_key + SESSION_COOKIE_PATH=/）
# 后台模板里的 /api/* 已在发布副本中改写为 /admin/api/*
application = DispatcherMiddleware(
    show_app, {"/admin": admin_app, "/updater": updater_app}
)

# gunicorn 入口
app = application

if __name__ == "__main__":
    from werkzeug.serving import run_simple

    run_simple("0.0.0.0", int(os.getenv("PORT", "3000")), application)
