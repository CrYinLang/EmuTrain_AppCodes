"""车次查询 API"""

from typing import Literal

from fastapi import APIRouter, HTTPException, Query
import httpx

from validation import (
    DATE_PATTERN,
    STATION_CODE_PATTERN,
    TRAIN_NUMBER_PATTERN,
    upstream_error,
)

router = APIRouter(prefix="/api/train", tags=["train"])

DEFAULT_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


@router.get("/stops")
async def get_train_stops(
    trainNumber: str = Query(..., pattern=TRAIN_NUMBER_PATTERN, description="车次号"),
    date: str = Query(..., pattern=DATE_PATTERN, description="日期 yyyy-MM-dd"),
    source: Literal["12306", "ctrip", "railRe"] = Query("ctrip", description="数据源"),
):
    """查询车次经停信息"""
    try:
        if source == "ctrip":
            return await _search_ctrip(trainNumber, date)
        elif source == "12306":
            return await _search_12306(trainNumber, date)
        else:
            return await _search_railre(trainNumber, date)
    except HTTPException:
        raise
    except Exception as e:
        raise upstream_error(f"train/stops source={source}", e)


async def _search_ctrip(train_number: str, date: str) -> list:
    """携程接口"""
    url = "https://m.ctrip.com/restapi/soa2/14674/json/GetTrainStopTimeInfo"
    headers = {
        **DEFAULT_HEADERS,
        "Content-Type": "application/json",
        "Referer": "https://m.ctrip.com/",
        "Origin": "https://m.ctrip.com",
    }
    body = {"TrainNumber": train_number, "DepartDate": date}

    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(url, headers=headers, json=body)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("RetCode") == 1 and data.get("StopList"):
                return [
                    {
                        "station_name": s.get("StationName"),
                        "arrive_time": s.get("ArriveTime"),
                        "leave_time": s.get("StartTime"),
                        "stop_duration": s.get("StopTime"),
                    }
                    for s in data["StopList"]
                ]
            return []
        raise upstream_error(f"ctrip returned {resp.status_code}")


async def _search_12306(train_number: str, date: str) -> list:
    """12306接口"""
    params = {
        "train_no": train_number.upper(),
        "start_station_telecode": "",
        "end_station_telecode": "",
        "depart_date": date.replace("-", ""),
    }
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            "https://kyfw.12306.cn/otn/czxx/queryByTrainNo",
            params=params,
            headers=DEFAULT_HEADERS,
        )
        if resp.status_code == 200:
            data = resp.json()
            stop_list = data.get("data", {}).get("data", [])
            return [
                {
                    "station_name": s.get("station_name"),
                    "arrive_time": s.get("arrive_time"),
                    "leave_time": s.get("start_time"),
                    "stop_duration": s.get("stopover_time"),
                }
                for s in stop_list
            ]
        raise upstream_error(f"12306 returned {resp.status_code}")


async def _search_railre(train_number: str, date: str) -> list:
    """rail.re接口"""
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            f"https://rail.re/api/train/{train_number.upper()}",
            params={"date": date},
            headers=DEFAULT_HEADERS,
        )
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list) and data:
                return [
                    {
                        "station_name": s.get("station_name"),
                        "arrive_time": s.get("arrive_time"),
                        "leave_time": s.get("departure_time"),
                        "stop_duration": s.get("stop_time"),
                    }
                    for s in data
                ]
            return []
        raise upstream_error(f"rail.re returned {resp.status_code}")


@router.get("/search-by-station")
async def search_train_by_station(
    fromStation: str = Query(..., pattern=STATION_CODE_PATTERN, description="出发站 telecode"),
    toStation: str = Query(..., pattern=STATION_CODE_PATTERN, description="到达站 telecode"),
    date: str = Query(..., pattern=DATE_PATTERN, description="日期 yyyy-MM-dd"),
    source: Literal["12306", "ctrip", "railRe"] = Query("railRe"),
):
    """按始发终到查询车次"""
    try:
        params = {
            "leftTicketDTO.train_date": date.replace("-", ""),
            "leftTicketDTO.from_station": fromStation.upper(),
            "leftTicketDTO.to_station": toStation.upper(),
            "purpose_codes": "ADULT",
        }
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            resp = await client.get(
                "https://kyfw.12306.cn/otn/leftTicket/queryG",
                params=params,
                headers={
                    **DEFAULT_HEADERS,
                    "Cookie": "_uab_collina=172000000000000; JSESSIONID=0",
                },
            )
            if resp.status_code == 200:
                try:
                    data = resp.json()
                    result_list = data.get("data", {}).get("result", [])
                    station_map = data.get("data", {}).get("map", {})
                    trains = []
                    for item in result_list:
                        parts = item.split("|")
                        if len(parts) > 10:
                            trains.append({
                                "trainCode": parts[3],
                                "from": station_map.get(parts[6], parts[6]),
                                "to": station_map.get(parts[7], parts[7]),
                                "leaveTime": parts[8],
                                "arriveTime": parts[9],
                                "duration": parts[10],
                            })
                    return trains
                except Exception:
                    pass
        return []
    except Exception as e:
        raise upstream_error("train/search-by-station", e)


@router.get("/search-by-code")
async def search_train_by_code(
    trainCode: str = Query(..., pattern=TRAIN_NUMBER_PATTERN, description="车次号，如 G1234"),
    date: str = Query(..., pattern=DATE_PATTERN, description="日期 yyyy-MM-dd"),
):
    """通过车次号查询 emu_no（12306 搜索接口）"""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                "https://search.12306.cn/search/v1/train/search",
                params={"keyword": trainCode, "date": date},
                headers=DEFAULT_HEADERS,
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") and data.get("data"):
                    results = []
                    for train in data["data"]:
                        code = train.get("station_train_code", "").strip()
                        from_s = train.get("from_station", "").strip()
                        to_s = train.get("to_station", "").strip()
                        if code == trainCode and from_s and to_s:
                            results.append({
                                "trainCode": code,
                                "from": from_s,
                                "to": to_s,
                            })
                    return results
            return []
    except Exception as e:
        raise upstream_error("train/search-by-code", e)
