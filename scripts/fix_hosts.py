#!/usr/bin/env python3
"""
修复hosts文件中的钉钉过期IP配置
需要管理员权限运行
"""
import os
import subprocess
import sys

HOSTS_PATH = "/etc/hosts"
BACKUP_PATH = "/etc/hosts.backup_before_fix"

def run_with_sudo(command):
    """使用sudo运行命令"""
    full_command = f"sudo {command}"
    result = subprocess.run(full_command, shell=True, capture_output=True, text=True)
    return result

def fix_hosts_file():
    """修复hosts文件"""
    print("=" * 60)
    print("修复hosts文件中的钉钉过期IP配置")
    print("=" * 60)
    print()

    # 读取当前hosts文件
    print(f"1. 读取 {HOSTS_PATH}...")
    try:
        with open(HOSTS_PATH, 'r') as f:
            content = f.read()
    except PermissionError:
        print("   ❌ 需要管理员权限！")
        print()
        print("请使用以下命令运行此脚本：")
        print(f"   sudo python3 {os.path.abspath(__file__)}")
        return False

    print("   ✅ 读取成功")
    print()

    # 备份原文件
    print(f"2. 备份到 {BACKUP_PATH}...")
    result = run_with_sudo(f"cp {HOSTS_PATH} {BACKUP_PATH}")
    if result.returncode == 0:
        print("   ✅ 备份成功")
    else:
        print("   ⚠️  备份失败，继续...")
    print()

    # 移除钉钉相关的过期配置
    print("3. 移除过期的钉钉IP配置...")
    lines_to_remove = [
        "47.97.25.34 dingtalk.com",
        "47.97.25.34 login.dingtalk.com",
        "47.97.25.34 api.dingtalk.com",
    ]

    new_lines = []
    removed_count = 0

    for line in content.split('\n'):
        # 检查是否是需要移除的行
        should_remove = False
        for pattern in lines_to_remove:
            if pattern in line:
                should_remove = True
                removed_count += 1
                break

        if not should_remove:
            new_lines.append(line)

    if removed_count > 0:
        print(f"   ✅ 移除了 {removed_count} 行过期配置")
    else:
        print("   ℹ️  没有找到需要移除的配置")
    print()

    # 写入新内容
    print("4. 写入修复后的hosts文件...")
    new_content = '\n'.join(new_lines)

    # 使用sudo写入
    result = run_with_sudo(f"tee {HOSTS_PATH} > /dev/null << 'EOF'\n{new_content}\nEOF")

    if result.returncode == 0:
        print("   ✅ 写入成功")
    else:
        print("   ❌ 写入失败")
        return False
    print()

    # 刷新DNS缓存
    print("5. 刷新DNS缓存...")
    result = run_with_sudo("dscacheutil -flushcache; killall -HUP mDNSResponder")
    if result.returncode == 0:
        print("   ✅ DNS缓存已刷新")
    else:
        print("   ⚠️  DNS缓存刷新失败（可能需要重启）")
    print()

    # 验证修复
    print("6. 验证修复结果...")
    try:
        with open(HOSTS_PATH, 'r') as f:
            verify_content = f.read()

        if "47.97.25.34 dingtalk.com" in verify_content:
            print("   ⚠️  警告: 仍然包含过期的钉钉IP配置")
        else:
            print("   ✅ 过期的钉钉IP配置已移除")
    except:
        pass
    print()

    print("=" * 60)
    print("修复完成！")
    print("=" * 60)
    print()
    print("接下来请运行:")
    print("  python scripts/publish_to_dingtalk.py")
    print()
    print("如需恢复原始配置:")
    print(f"  sudo cp {BACKUP_PATH} {HOSTS_PATH}")
    print(f"  sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder")

    return True

if __name__ == "__main__":
    # 检查是否有sudo权限
    if os.geteuid() != 0:
        print("此脚本需要管理员权限运行")
        print()
        print("请使用以下命令:")
        print(f"  sudo python3 {os.path.abspath(__file__)}")
        sys.exit(1)

    fix_hosts_file()
