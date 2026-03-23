#!/bin/bash
# 货代直客招标情报服务 - API 停止脚本

if [ -f /tmp/api_server.pid ]; then
    pid=$(cat /tmp/api_server.pid)
    if ps -p $pid > /dev/null 2>&1; then
        echo "正在停止 API 服务 (PID: $pid)..."
        kill $pid
        sleep 2
        if ps -p $pid > /dev/null 2>&1; then
            echo "强制停止服务..."
            kill -9 $pid
        fi
        echo "✅ 服务已停止"
    else
        echo "服务未运行"
    fi
    rm -f /tmp/api_server.pid
else
    echo "服务未运行"
fi

# 清理可能残留的进程
pkill -f "python3 -m src.main" 2>/dev/null
