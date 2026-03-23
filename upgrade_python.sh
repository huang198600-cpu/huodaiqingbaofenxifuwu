#!/bin/bash
# Python 3.8.18 升级脚本
# 适用于 CentOS/RHEL 8
# 需要 sudo 权限

set -e

echo "============================================"
echo "Python 3.8.18 升级脚本"
echo "============================================"
echo ""
echo "⚠️  注意：此脚本将："
echo "  1. 安装编译依赖（需要 sudo）"
echo "  2. 下载并编译 Python 3.8.18"
echo "  3. 安装到 /usr/local/bin"
echo "  4. 配置为系统默认 Python 3"
echo ""
echo "预计耗时：15-20 分钟（主要是编译时间）"
echo ""
read -p "是否继续？(y/n): " confirm

if [ "$confirm" != "y" ]; then
    echo "已取消"
    exit 0
fi

echo ""
echo "============================================"
echo "步骤 1/8: 安装编译依赖"
echo "============================================"

sudo yum install -y \
    gcc \
    make \
    openssl-devel \
    bzip2-devel \
    zlib-devel \
    libffi-devel \
    sqlite-devel \
    wget

echo ""
echo "✅ 编译依赖安装完成"
echo ""

echo "============================================"
echo "步骤 2/8: 下载 Python 3.8.18 源码"
echo "============================================"

cd /tmp
wget https://www.python.org/ftp/python/3.8.18/Python-3.8.18.tgz

echo "✅ 下载完成"
echo ""

echo "============================================"
echo "步骤 3/8: 解压源码"
echo "============================================"

tar -xzf Python-3.8.18.tgz
cd Python-3.8.18

echo "✅ 解压完成"
echo ""

echo "============================================"
echo "步骤 4/8: 配置编译选项"
echo "============================================"

./configure \
    --prefix=/usr/local \
    --enable-optimizations \
    --enable-shared \
    --with-ssl \
    --with-sqlite3 \
    LDFLAGS="-Wl,-rpath /usr/local/lib"

echo "✅ 配置完成"
echo ""

echo "============================================"
echo "步骤 5/8: 编译 Python（耗时最长）"
echo "============================================"

make -j$(nproc)

echo "✅ 编译完成"
echo ""

echo "============================================"
echo "步骤 6/8: 安装 Python"
echo "============================================"

sudo make altinstall

echo "✅ 安装完成"
echo ""

echo "============================================"
echo "步骤 7/8: 配置动态链接库"
echo "============================================"

echo "/usr/local/lib" | sudo tee /etc/ld.so.conf.d/python38.conf
sudo ldconfig

echo "✅ 动态链接库配置完成"
echo ""

echo "============================================"
echo "步骤 8/8: 验证安装"
echo "============================================"

echo ""
echo "Python 3.8.18 安装验证："
echo "  版本信息:"
/usr/local/bin/python3.8 --version

echo ""
echo "  pip 版本:"
/usr/local/bin/python3.8 -m pip --version

echo ""
echo "  链接检查:"
ls -la /usr/local/bin/python3.8

echo ""
echo "============================================"
echo "✅ Python 3.8.18 升级完成！"
echo "============================================"
echo ""
echo "下一步操作："
echo "  1. 创建软链接: sudo ln -sf /usr/local/bin/python3.8 /usr/bin/python3"
echo "  2. 重新安装依赖: pip install -r requirements-py36.txt"
echo "  3. 验证tiktoken: pip install tiktoken"
echo ""
