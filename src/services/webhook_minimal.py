"""
最简化的 Webhook 服务 - 不依赖 FastAPI 高级功能
"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import uvicorn
import logging
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建应用，不添加任何中间件
app = FastAPI(title="Webhook")

received_data = []


@app.get("/")
async def root():
    return {"status": "running", "service": "webhook"}


@app.post("/webhook/dingtalk")
async def webhook(request: Request):
    body = await request.body()
    logger.info(f"收到: {body}")
    received_data.append({"data": body.decode()})
    return JSONResponse({"success": True})


@app.get("/webhook/received")
async def get_data():
    return {"count": len(received_data), "data": received_data}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8083, log_level="info")
