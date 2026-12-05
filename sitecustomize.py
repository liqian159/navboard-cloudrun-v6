"""启动钩子：先链式加载环境里已有的 sitecustomize，再挂上 demo 适配。

WorkBuddy 运行时自带一个安全删除 shim，直接覆盖它会破坏沙箱行为，所以这里按
它自己的做法：按文件路径加载其它 sitecustomize，再执行本目录的适配逻辑。
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

_SELF = Path(__file__).resolve()

# 1) 链式加载其它 sitecustomize（WorkBuddy 安全删除 shim 等）
for _entry in list(sys.path):
    if not _entry:
        continue
    try:
        _candidate = (Path(_entry) / "sitecustomize.py").resolve()
    except OSError:
        continue
    if _candidate == _SELF or not _candidate.is_file():
        continue
    if any(
        getattr(mod, "__file__", None) and Path(mod.__file__).resolve() == _candidate
        for mod in list(sys.modules.values())
        if mod is not None
    ):
        continue
    try:
        _spec = importlib.util.spec_from_file_location(
            "_chained_sitecustomize_" + str(abs(hash(str(_candidate))) % 100000), _candidate
        )
        if _spec and _spec.loader:
            _mod = importlib.util.module_from_spec(_spec)
            _spec.loader.exec_module(_mod)
    except Exception:
        # 环境钩子失败不应阻断 demo 启动
        pass

# 2) demo 运行时适配
if os.getenv("NAVBOARD_DEMO") == "1":
    try:
        import demo_compat

        demo_compat.apply()
    except Exception as exc:  # 显式暴露，避免静默降级成连生产 MySQL
        sys.stderr.write(f"[navboard-demo] 适配加载失败: {exc}\n")
