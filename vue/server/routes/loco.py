"""机车查询 API"""

from typing import Literal

from fastapi import APIRouter, Query
import data_loader
from search import filter_by_loco_depot
from validation import KEYWORD_MAX_LENGTH

router = APIRouter(prefix="/api/loco", tags=["loco"])


@router.get("/search")
async def search_loco(
    input: str = Query(..., min_length=1, max_length=KEYWORD_MAX_LENGTH, description="车号或配属段"),
    type: Literal["number", "depot"] = Query("number", description="搜索类型"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """机车搜索"""
    kw = input.strip()

    loco_data = data_loader.loco_data
    if type == "number":
        matched = [r for r in loco_data if kw in (r.get("车组号") or "")]
    else:
        matched = filter_by_loco_depot(loco_data, kw)

    total = len(matched)
    total_pages = (total + page_size - 1) // page_size if total else 0
    start = (page - 1) * page_size
    page_data = matched[start:start + page_size]

    return {
        "results": [
            {
                "model": r.get("model", ""),
                "number": r.get("车组号", ""),
                "depot": r.get("配属段", ""),
            }
            for r in page_data
        ],
        "total": total,
        "page": page,
        "totalPages": total_pages,
    }
