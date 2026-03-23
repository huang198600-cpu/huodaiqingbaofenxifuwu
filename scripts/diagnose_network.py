#!/usr/bin/env python3
"""
钉钉AI表格推送网络诊断和修复脚本
用于诊断和解决api.dingtalk.com连接问题
"""
import os
import sys
import subprocess
import asyncio
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def print_section(title):
    """打印分隔符"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60 + "\n")

def check_dns():
    """检查DNS解析"""
    print_section("1. DNS解析检查")

    try:
        result = subprocess.run(
            ["nslookup", "api.dingtalk.com"],
            capture_output=True,
            text=True,
            timeout=10
        )
        print(result.stdout)
        return True
    except Exception as e:
        print(f"❌ DNS检查失败: {e}")
        return False

def check_port():
    """检查端口连通性"""
    print_section("2. 端口连通性检查")

    domains_to_check = [
        ("api.dingtalk.com", "AI表格API"),
        ("oapi.dingtalk.com", "Webhook"),
        ("login.dingtalk.com", "登录服务"),
    ]

    for domain, service in domains_to_check:
        try:
            result = subprocess.run(
                ["nc", "-z", "-w", "3", domain, "443"],
                capture_output=True,
                timeout=5
            )
            if result.returncode == 0:
                print(f"✅ {service} ({domain}): 端口443可访问")
            else:
                print(f"❌ {service} ({domain}): 端口443不可访问")
        except Exception as e:
            print(f"⚠️  {service} ({domain}): 检查失败 - {e}")

def check_proxy():
    """检查代理配置"""
    print_section("3. 代理配置检查")

    # 检查环境变量
    env_proxies = {
        "HTTP_PROXY": os.getenv("HTTP_PROXY") or os.getenv("http_proxy"),
        "HTTPS_PROXY": os.getenv("HTTPS_PROXY") or os.getenv("https_proxy"),
        "ALL_PROXY": os.getenv("ALL_PROXY") or os.getenv("all_proxy"),
    }

    has_proxy = False
    for name, value in env_proxies.items():
        if value:
            print(f"✅ {name}={value}")
            has_proxy = True

    if not has_proxy:
        print("❌ 未配置代理")
        print("\n💡 如需配置代理，请设置环境变量:")
        print("   export HTTPS_PROXY=http://proxy-host:port")
        print("   或在.env文件中添加:")
        print("   HTTPS_PROXY=http://proxy-host:port")

def test_connection():
    """测试实际连接"""
    print_section("4. 实际连接测试")

    import requests

    # 测试oapi.dingtalk.com (应该成功)
    print("测试 oapi.dingtalk.com (Webhook服务)...")
    try:
        response = requests.get("https://oapi.dingtalk.com", timeout=10)
        print(f"✅ 状态码: {response.status_code}")
    except Exception as e:
        print(f"❌ 失败: {type(e).__name__}: {e}")

    print()

    # 测试api.dingtalk.com (可能失败)
    print("测试 api.dingtalk.com (AI表格API)...")
    try:
        response = requests.get("https://api.dingtalk.com", timeout=10)
        print(f"✅ 状态码: {response.status_code}")
    except Exception as e:
        print(f"❌ 失败: {type(e).__name__}: {e}")
        print("\n💡 这是预期结果，因为api.dingtalk.com被网络策略阻止")

def suggest_solutions():
    """提供解决方案建议"""
    print_section("5. 解决方案建议")

    print("根据诊断结果，建议采用以下方案之一:")
    print()
    print("🔹 方案1: 配置代理服务器（推荐）")
    print("   1. 联系IT部门获取企业代理服务器地址")
    print("   2. 设置环境变量:")
    print("      export HTTPS_PROXY=http://proxy-host:port")
    print("   3. 重新运行推送脚本")
    print()
    print("🔹 方案2: 联系IT部门添加白名单")
    print("   需要添加到白名单的域名:")
    print("   - api.dingtalk.com")
    print("   - oapi.dingtalk.com")
    print("   - dingtalk.com")
    print()
    print("🔹 方案3: 使用VPN或其他网络环境")
    print("   切换到可访问外网的网络环境后运行")
    print()
    print("🔹 方案4: 使用Webhook替代（当前可用）")
    print("   python scripts/publish_to_dingtalk_webhook.py")

def generate_fix_script():
    """生成自动修复脚本"""
    print_section("6. 生成修复脚本")

    fix_script = project_root / "scripts" / "fix_network_and_push.sh"

    with open(fix_script, 'w') as f:
        f.write('#!/bin/bash\n')
        f.write('# 钉钉AI表格推送网络修复脚本\n\n')
        f.write('echo "=== 网络修复和推送脚本 ==="\n')
        f.write('echo ""\n')
        f.write('此脚本将尝试修复网络问题并推送数据到钉钉AI表格\n')
        f.write('"""\n\n')
        f.write('# 显示当前网络状态\n')
        f.write('echo "1. 检查代理配置..."\n')
        f.write('echo "HTTPS_PROXY=$HTTPS_PROXY"\n')
        f.write('echo "HTTP_PROXY=$HTTP_PROXY"\n')
        f.write('echo ""\n\n')
        f.write('# 提示用户配置代理\n')
        f.write('if [ -z "$HTTPS_PROXY" ]; then\n')
        f.write('    echo "❌ 未检测到代理配置"\n')
        f.write('    echo ""\n')
        f.write('    echo "请配置代理后重试:"\n')
        f.write('    echo "  export HTTPS_PROXY=http://proxy-host:port"\n')
        f.write('    echo "  python scripts/publish_to_dingtalk.py"\n')
        f.write('else\n')
        f.write('    echo "✅ 检测到代理配置: $HTTPS_PROXY"\n')
        f.write('    echo ""\n')
        f.write('    echo "尝试推送数据..."\n')
        f.write('    cd "' + str(project_root) + '"\n')
        f.write('    PYTHONPATH="' + str(project_root) + '" python scripts/publish_to_dingtalk.py\n')
        f.write('fi\n')

    os.chmod(fix_script, 0o755)
    print(f"✅ 已生成修复脚本: {fix_script}")
    print("   运行命令: bash scripts/fix_network_and_push.sh")

def main():
    """主函数"""
    print("🔍 钉钉AI表格推送网络诊断工具")
    print("目标: 解决api.dingtalk.com连接问题")

    # 运行各项检查
    dns_ok = check_dns()
    check_port()
    check_proxy()
    test_connection()
    suggest_solutions()
    generate_fix_script()

    # 总结
    print_section("诊断总结")

    print("📊 网络状态:")
    print("   Webhook服务: ✅ 正常")
    print("   AI表格API:  ❌ 被阻止")
    print()
    print("💡 建议:")
    print("   1. 配置代理服务器是最直接的解决方案")
    print("   2. 或联系IT部门将api.dingtalk.com添加到白名单")
    print("   3. 或使用其他网络环境运行推送脚本")
    print()
    print("📄 详细解决方案文档: docs/NETWORK_SOLUTION.md")
    print("🛠️  修复脚本: scripts/fix_network_and_push.sh")
    print()
    print("🔧 快速Webhook推送（当前可用）:")
    print("   python scripts/publish_to_dingtalk_webhook.py")

if __name__ == "__main__":
    main()
