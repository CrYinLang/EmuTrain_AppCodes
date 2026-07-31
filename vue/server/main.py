"""EmuTrain 后端 - FastAPI"""

import sys
from pathlib import Path

# 把 backend 目录加到 Python path
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import config
import data_loader
from routes import emu, train, station, coach, loco


app = FastAPI(
    title="EmuTrain API",
    version="1.0.0",
    docs_url=None if config.PRODUCTION else "/docs",
    redoc_url=None if config.PRODUCTION else "/redoc",
    openapi_url=None if config.PRODUCTION else "/openapi.json",
)

# CORS - 只允许显式配置的来源
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.allowed_origins(),
    allow_methods=["GET"],
    allow_headers=["Content-Type"],
)

# 路由
app.include_router(emu.router)
app.include_router(train.router)
app.include_router(station.router)
app.include_router(coach.router)
app.include_router(loco.router)

# 静态文件 - 车型图标
assets_dir = Path(__file__).parent.parent / "assets"
if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")


@app.on_event("startup")
async def startup():
    data_loader.load_all()


@app.get("/api/health")
async def health():
    return {"status": "ok" if data_loader.train_data else "loading"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=config.HOST, port=config.PORT)
