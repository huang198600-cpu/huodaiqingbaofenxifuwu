"""
钉钉 Webhook 接收服务 - 替代方案

当 api.dingtalk.com:443 被阻止时，可以使用 Webhook 方式：

1. 在本地/服务器运行此 Webhook 服务
2. 在钉钉自动化中配置 Webhook URL
3. 钉钉会主动推送数据到 Webhook

参考：https://open.dingtalk.com/document/connection/webhook-sync-data
"""
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any
import uvicorn
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="钉钉 Webhook 接收服务")

# 添加 CORS 支持
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# 存储接收到的数据（用于测试）
received_data = []


@app.get("/")
async def root():
    return {
        "service": "钉钉 Webhook 接收服务",
        "status": "running",
        "usage": "POST /webhook/dingtalk 接收钉钉推送的数据"
    }


@app.post("/webhook/dingtalk")
async def receive_dingtalk_webhook(request: Request):
    """接收钉钉 Webhook 推送的数据"""
    try:
        # 获取原始请求体
        body = await request.body()
        content_type = request.headers.get("content-type", "")

        logger.info(f"收到 Webhook 请求")
        logger.info(f"Content-Type: {content_type}")
        logger.info(f"Body: {body.decode('utf-8', errors='ignore')}")

        # 解析 JSON 数据
        try:
            import json
            data = json.loads(body)
            received_data.append(data)
            logger.info(f"解析后的数据: {data}")
        except json.JSONDecodeError:
            logger.warning("无法解析 JSON，保存原始数据")
            data = {"raw": body.decode('utf-8', errors='ignore')}
            received_data.append(data)

        return JSONResponse({
            "success": True,
            "message": "数据已接收"
        })

    except Exception as e:
        logger.error(f"处理 Webhook 时出错: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/webhook/received")
async def get_received_data():
    """获取已接收的数据（用于测试）"""
    return {
        "count": len(received_data),
        "data": received_data
    }


@app.post("/webhook/test")
async def test_webhook(data: Dict[str, Any]):
    """测试 Webhook 接收"""
    logger.info(f"收到测试数据: {data}")
    received_data.append({"test": True, "data": data})
    return {
        "success": True,
        "message": "测试数据已接收"
    }


def start_webhook_server(port: int = 8080):
    """启动 Webhook 服务器"""
    logger.info(f"启动 Webhook 服务器在端口 {port}")
    logger.info(f"Webhook URL: http://localhost:{port}/webhook/dingtalk")
    logger.info(f"测试端点: http://localhost:{port}/webhook/test")
    logger.info(f"查看接收的数据: http://localhost:{port}/webhook/received")

    uvicorn.run(app, host="0.0.0.0", port=port)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="钉钉 Webhook 接收服务")
    parser.add_argument("--port", type=int, default=8080, help="服务端口")
    args = parser.parse_args()

    start_webhook_server(args.port)
