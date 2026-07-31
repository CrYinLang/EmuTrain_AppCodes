"""运行时配置 - 通过环境变量控制部署行为"""

import os

# 是否为生产环境（生产环境关闭交互式文档、隐藏内部错误细节）
PRODUCTION = os.getenv("EMUTRAIN_ENV", "development").lower() == "production"

# 允许的跨域来源，逗号分隔；生产环境必须显式配置
DEFAULT_DEV_ORIGINS = "http://localhost:35661,http://127.0.0.1:35661"


def allowed_origins() -> list[str]:
    raw = os.getenv("EMUTRAIN_ALLOWED_ORIGINS")
    if raw is None:
        raw = "" if PRODUCTION else DEFAULT_DEV_ORIGINS
    return [o.strip() for o in raw.split(",") if o.strip()]


# 监听地址，默认只监听回环地址，需要对外暴露时显式设置
HOST = os.getenv("EMUTRAIN_HOST", "127.0.0.1")
PORT = int(os.getenv("EMUTRAIN_PORT", "8001"))
