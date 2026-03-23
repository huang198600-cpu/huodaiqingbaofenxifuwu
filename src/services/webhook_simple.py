"""
简化的 Webhook 接收服务
"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import logging
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="钉钉 Webhook 接收服务",
    description="接收钉钉推送的数据"
)

# 添加 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# 存储接收的数据
received_data = []


@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "钉钉 Webhook 接收服务",
        "status": "running",
        "endpoints": {
            "POST /webhook/dingtalk": "接收钉钉推送",
            "GET /webhook/received": "查看接收的数据",
            "POST /webhook/test": "测试端点"
        }
    }


@app.post("/webhook/dingtalk")
async def receive_webhook(request: Request):
    """接收钉钉 Webhook"""
    try:
        # 获取原始数据
        body = await request.body()
        body_str = body.decode('utf-8', errors='ignore')

        logger.info(f"收到 Webhook: {body_str}")

        # 尝试解析 JSON
        try:
            data = json.loads(body_str)
            received_data.append(data)
        except:
            received_data.append({"raw": body_str})

        return JSONResponse({"success": True, "message": "已接收"})

    except Exception as e:
        logger.error(f"错误: {e}")
        return JSONResponse({"success": False, "error": str(e)})


@app.get("/webhook/received")
async def get_received():
    """获取接收的数据"""
    return {
        "count": len(received_data),
        "data": received_data
    }


@app.post("/webhook/test")
async def test_webhook(request: Request):
    """测试端点"""
    try:
        body = await request.body()
        data = json.loads(body.decode('utf-8'))

        logger.info(f"测试数据: {data}")
        received_data.append({"test": True, "data": data})

        return JSONResponse({"success": True, "message": "测试数据已接收"})
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)})


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8082, help="端口")
    args = parser.parse_args()

    logger.info(f"启动 Webhook 服务在端口 {args.port}")
    uvicorn.run(app, host="0.0.0.0", port=args.port, log_level="info")
