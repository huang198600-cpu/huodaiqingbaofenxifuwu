#!/usr/bin/env python3
"""
调试脚本：检查企业官网结构
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import httpx
from bs4 import BeautifulSoup


async def check_website():
    """检查网站结构"""
    url = "https://www.byd.com"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    print(f"正在检查: {url}")

    async with httpx.AsyncClient(timeout=30.0, headers=headers, follow_redirects=True) as client:
        try:
            # 获取首页
            response = await client.get(url)
            print(f"\n首页状态码: {response.status_code}")

            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')

                # 查找所有链接
                print(f"\n查找招标相关链接...")
                tender_links = []

                for link in soup.find_all('a', href=True):
                    text = link.get_text(strip=True)
                    href = link.get('href', '')

                    # 检查是否包含招标相关关键词
                    keywords = ['招标', '采购', '供应商', 'supplier', 'purchase', 'tender', 'procurement']
                    if any(kw in text.lower() or kw in href.lower() for kw in keywords):
                        tender_links.append({
                            'text': text[:50],
                            'href': href[:100]
                        })

                if tender_links:
                    print(f"\n找到 {len(tender_links)} 个招标相关链接:")
                    for i, link in enumerate(tender_links[:10], 1):
                        print(f"  {i}. {link['text']} -> {link['href']}")
                else:
                    print("未找到招标相关链接")

                # 显示网站标题
                title = soup.find('title')
                if title:
                    print(f"\n网站标题: {title.get_text(strip=True)}")

                # 显示部分导航链接
                print("\n主要导航链接:")
                nav_links = soup.find_all('nav')[:2]
                for nav in nav_links:
                    for link in nav.find_all('a', href=True)[:10]:
                        text = link.get_text(strip=True)
                        if text:
                            print(f"  - {text}")
                            break
                    break

        except Exception as e:
            print(f"错误: {e}")


if __name__ == "__main__":
    asyncio.run(check_website())
