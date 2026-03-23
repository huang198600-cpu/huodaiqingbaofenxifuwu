from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.api import tenders
from src.config import get_settings

settings = get_settings()

app = FastAPI(
    title="货代直客招标情报服务",
    description="自动采集并推送制造业招标信息",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(tenders.router)

@app.get("/")
async def root():
    return {
        "message": "货代直客招标情报服务API",
        "version": "0.1.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    import sys

    # Python 3.6 不支持 reload 模式，强制禁用
    use_reload = settings.debug and sys.version_info >= (3, 7)

    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=use_reload
    )
