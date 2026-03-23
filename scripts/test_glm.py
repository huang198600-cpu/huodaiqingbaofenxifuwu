#!/usr/bin/env python3
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.services.glm_searcher import search_with_glm

async def test_glm():
    """测试GLM API连接"""
    print("=" * 70)
    print("🧪 GLM API 连接测试")
    print("=" * 70)
    
    # 测试搜索
    test_query = "比亚迪 国际物流 招标"
    print(f"\n测试查询: {test_query}")
    
    try:
        results = await search_with_glm(test_query, 2))
        print(f"✅ 连接成功！找到 {len(results)} 条结果")
        
        if results:
            print("\n前3条结果:")
            for i, item in enumerate(results[:3], 1):
                title = item.get('title', 'N/A')[:60]
                print(f"{i}. {title}")
        
        print("\n" + "=" * 70)
        print("✅ GLM API 工作正常！")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")

if __name__ == "__main__":
    asyncio.run(test_glm())
