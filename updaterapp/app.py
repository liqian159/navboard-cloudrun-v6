"""数据更新服务子应用，挂载在 /updater。

与后台共享登录态：相同 secret_key + SESSION_COOKIE_PATH=/（因为 DispatcherMiddleware
下子应用 request.path 不含前缀，cookie path 必须覆盖 /admin 与 /updater 两者）。
"""
from __future__ import annotations

import os

import admin_config
import data_service
from flask import Flask, jsonify, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.secret_key = os.getenv("ADMIN_SECRET_KEY", admin_config.ADMIN_SECRET_KEY)
# cookie 必须同时覆盖 /admin 和 /updater，故设为根路径
app.config["SESSION_COOKIE_PATH"] = "/"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = 86400


@app.before_request
def require_auth():
    path = request.path
    if path == "/health":
        return None
    if session.get("admin_logged_in") is True:
        return None
    if path.startswith("/api/"):
        return jsonify({"success": False, "message": "未登录"}), 401
    return redirect("/admin/login")


@app.route("/")
def index():
    return render_template("updater.html")


@app.route("/api/status")
def api_status():
    return jsonify({"success": True, "data": data_service.get_status()})


@app.route("/api/history")
def api_history():
    return jsonify({"success": True, "data": data_service.get_history()})


@app.route("/api/rebuild", methods=["POST"])
def api_rebuild():
    trigger = request.values.get("trigger", "manual")
    result = data_service.rebuild(trigger=trigger)
    return jsonify(result), (200 if result.get("success") else 500)


@app.route("/health")
def health():
    return jsonify({"success": True, "message": "ok"})
