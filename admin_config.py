"""NavBoard 后台登录凭据。

- 线上发布时优先读环境变量 ADMIN_USER / ADMIN_PASSWORD / ADMIN_SECRET_KEY；
- 环境变量未注入时用本文件默认值（发布平台无法配置环境变量时的兜底）。
- 修改密码后需重新发布才生效。
"""
ADMIN_USER = "admin"
ADMIN_PASSWORD = "4ilYz3k5yQ5yilvU"
ADMIN_SECRET_KEY = "79a07029f750756debf54f3b672e9a0ebcf7c91b8009b0fdcfc9a7c566c282ac"
