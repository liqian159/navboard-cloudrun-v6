import hmac
import os

import admin_config
from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .admindata.data import (
    create_strategy,
    delete_strategy,
    get_dashboard_stats,
    get_nav_rows,
    get_strategies,
    get_strategy,
    update_strategy,
)

app = Flask(__name__)

# 表单登录：环境变量优先，配置文件兜底；/health 不拦截，便于探活
ADMIN_USER = os.getenv("ADMIN_USER", admin_config.ADMIN_USER)
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", admin_config.ADMIN_PASSWORD)
app.secret_key = os.getenv("ADMIN_SECRET_KEY", admin_config.ADMIN_SECRET_KEY)

# session cookie 设为根路径，使 /admin 与 /updater 两个子应用共享登录态。
# 看板（根路径）不使用 session，不受影响。
app.config["SESSION_COOKIE_PATH"] = "/"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = 86400  # 24h


@app.before_request
def require_auth():
    path = request.path
    # 白名单：探活、登录页、静态资源
    if path in ("/health", "/login") or path.startswith("/static/"):
        return None
    if session.get("admin_logged_in") is True:
        return None
    # API 未登录返回 401 JSON，页面未登录跳转登录页
    if path.startswith("/api/"):
        return jsonify({"success": False, "message": "未登录"}), 401
    # 后台是单页应用，登录后统一回首页；不要透传子应用路径（DispatcherMiddleware
    # 下 request.path 不含 /admin 前缀，透传 "/" 会跳到根路径看板）。
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    next_url = request.values.get("next", "")
    # 防开放重定向：只接受本站相对路径
    if not next_url.startswith("/") or next_url.startswith("//"):
        next_url = url_for("index")

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if (
            hmac.compare_digest(username, ADMIN_USER)
            and hmac.compare_digest(password, ADMIN_PASSWORD)
        ):
            session.clear()
            session["admin_logged_in"] = True
            session.permanent = True
            return redirect(next_url)
        error = "用户名或密码错误"

    return render_template("login.html", error=error, next_url=next_url)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def index():
    return render_template("admin.html")


@app.route("/api/strategies", methods=["GET"])
def api_get_strategies():
    strategies = get_strategies()
    return jsonify({"success": True, "data": strategies})


@app.route("/api/strategies/<strategy_id>", methods=["GET"])
def api_get_strategy(strategy_id):
    strategy = get_strategy(strategy_id)
    if not strategy:
        return jsonify({"success": False, "message": "策略不存在"}), 404
    return jsonify({"success": True, "data": strategy})


@app.route("/api/strategies", methods=["POST"])
def api_create_strategy():
    payload = request.get_json(force=True)
    create_strategy(payload)
    return jsonify({"success": True, "message": "策略已创建"})


@app.route("/api/strategies/<strategy_id>", methods=["PUT"])
def api_update_strategy(strategy_id):
    payload = request.get_json(force=True)
    update_strategy(strategy_id, payload)
    return jsonify({"success": True, "message": "策略已更新"})


@app.route("/api/strategies/<strategy_id>", methods=["DELETE"])
def api_delete_strategy(strategy_id):
    # 默认软删除：is_active = 0
    delete_strategy(strategy_id)
    return jsonify({"success": True, "message": "策略已隐藏"})


@app.route("/api/nav", methods=["GET"])
def api_get_nav():
    strategy_id = request.args.get("strategy_id")
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    keyword = request.args.get("keyword")
    order = request.args.get("order", "desc")
    limit = request.args.get("limit", type=int) or 500

    rows = get_nav_rows(
        strategy_id=strategy_id,
        start_date=start_date,
        end_date=end_date,
        keyword=keyword,
        order=order,
        limit=limit,
    )
    return jsonify({"success": True, "data": rows})


@app.route("/api/stats", methods=["GET"])
def api_get_stats():
    stats = get_dashboard_stats()
    return jsonify({"success": True, "data": stats})


@app.route("/health")
def health():
    return jsonify({"success": True, "message": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5007, debug=True)
