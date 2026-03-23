#!/bin/bash
# 货代直客招标情报服务 - API 启动脚本

cd "$(dirname "$0")"

# 检查是否已在运行
if [ -f /tmp/api_server.pid ]; then
    pid=$(cat /tmp/api_server.pid)
    if ps -p $pid > /dev/null 2>&1; then
        echo "服务已在运行 (PID: $pid)"
        echo "如需重启，请先运行: ./stop_api.sh"
        exit 1
    fi
fi

# 启动服务
echo "正在启动 API 服务..."
python3 -m src.main > /tmp/api_server.log 2>&1 &
echo $! > /tmp/api_server.pid

# 等待服务启动
sleep 3

# 检查服务状态
if ps -p $(cat /tmp/api_server.pid) > /dev/null 2>&1; then
    echo "✅ API 服务启动成功！"
    echo "   PID: $(cat /tmp/api_server.pid)"
    echo "   地址: http://0.0.0.0:8000"
    echo "   日志: tail -f /tmp/api_server.log"
    echo ""
    echo "测试命令："
    echo "  curl http://localhost:8000/health"
    echo "  curl http://localhost:8000/api/tenders/"
else
    echo "❌ API 服务启动失败！"
    echo "查看日志: cat /tmp/api_server.log"
    exit 1
fi
