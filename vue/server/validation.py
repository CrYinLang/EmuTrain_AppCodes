"""公共参数校验规则与错误处理"""

import logging

from fastapi import HTTPException

logger = logging.getLogger("emutrain")

# 允许的输入格式（用于拼接上游 URL 的参数必须严格校验）
TRAIN_NUMBER_PATTERN = r"^[A-Za-z0-9]{1,12}$"
EMU_NO_PATTERN = r"^[A-Za-z0-9\-]{1,32}$"
STATION_CODE_PATTERN = r"^[A-Za-z]{2,8}$"
DATE_PATTERN = r"^\d{4}-\d{2}-\d{2}$"

# 本地搜索关键词长度上限，避免超长输入导致的无谓扫描
KEYWORD_MAX_LENGTH = 64


def upstream_error(context: str, exc: Exception | None = None) -> HTTPException:
    """记录上游异常细节到日志，只向客户端返回通用信息"""
    logger.warning("upstream request failed: %s", context, exc_info=exc)
    return HTTPException(502, "上游数据源查询失败，请稍后重试")
