# Python 3.8 升级后的后续步骤

升级完成后，按顺序执行以下步骤：

## ✅ 步骤 1：验证 Python 3.8 安装成功

```bash
# 查看版本
/usr/local/bin/python3.8 --version

# 预期输出：Python 3.8.18
```

---

## ✅ 步骤 2：设置 Python 3.8 为系统默认

```bash
# 创建软链接
sudo ln -sf /usr/local/bin/python3.8 /usr/bin/python3

# 验证默认版本
python3 --version

# 预期输出：Python 3.8.18
```

---

## ✅ 步骤 3：重新安装项目依赖

由于 Python 版本升级，需要重新安装所有依赖包：

```bash
cd /home/hr/huodaiqingbaofenxifuwu

# 安装基础依赖
pip3 install --upgrade pip
pip3 install wheel

# 安装项目依赖
pip3 install -r requirements-py36.txt
```

**注意**：
- 如果某些包安装失败，可能需要先安装系统依赖
- 例如：`sudo yum install -y openssl-devel bzip2-devel`

---

## ✅ 步骤 4：安装 tiktoken（Tavily SDK 依赖）

```bash
pip3 install tiktoken
```

**验证安装**：
```bash
python3 -c "import tiktoken; print('tiktoken version:', tiktoken.__version__)"
```

---

## ✅ 步骤 5：安装 Tavily SDK 和 OpenAI

```bash
pip3 install tavily-python==0.3.0 openai
```

**验证安装**：
```bash
python3 -c "from tavily import TavilyClient; print('Tavily installed successfully')"
```

---

## ✅ 步骤 6：测试 Tavily 客户端

```bash
python3 -c "from src.services.tavily_client import search_tenders; results = search_tenders(company_name='比亚迪'); print('测试通过！找到{}条结果'.format(len(results)))"
```

**预期输出**：
```
测试通过！找到X条结果
```

---

## ✅ 步骤 7：验证完整功能

运行一次完整的数据收集测试：

```bash
python3 scripts/collect_with_tavily.py company 比亚迪
```

**预期输出**：
```
🔍 Searching for tenders...
✅ Found X search results
📝 Extracting tender information...
✅ Extracted X tender records
🔗 Verifying URLs...
✅ X URLs verified
💾 Saving to database...
✅ Saved X tenders
```

---

## 🎯 完成标志

当看到以下所有输出时，升级和配置就完成了：

✅ Python 3.8.18 安装成功
✅ 设为系统默认 Python 3
✅ 所有项目依赖安装完成
✅ tiktoken 安装成功
✅ Tavily SDK 安装成功
✅ 测试搜索通过

---

## 📋 检查清单

在执行完上述步骤后，请回复：

- [ ] Python 3.8 版本验证通过
- [ ] 默认 Python 3 已设置
- [ ] 项目依赖安装完成
- [ ] tiktoken 安装成功
- [ ] Tavily 客户端测试通过
- [ ] 完整功能测试通过

---

## ❓ 如果遇到问题

### 问题 1：pip install 失败

**解决方案**：
```bash
# 升级 pip
python3 -m pip install --upgrade pip

# 如果还失败，安装系统依赖
sudo yum install -y openssl-devel bzip2-devel zlib-devel
```

### 问题 2：tiktoken 安装失败

**解决方案**：
```bash
# 先安装编译依赖
sudo yum install -y python3-devel

# 重新安装
pip3 install tiktoken
```

### 问题 3：找不到模块

**解决方案**：
```bash
# 确认使用正确的 Python
which python3
python3 --version  # 应该显示 3.8.18

# 查看已安装的包
pip3 list | grep -E "tavily|openai|tiktoken"
```

---

## 📍 当前状态

**等待您执行**: Python 3.8 升级脚本

**升级完成后**: 请回来告诉我结果，我会继续执行后续步骤 1-7

---

**文件位置**：
- 升级脚本: `upgrade_python.sh`
- 后续指南: `PYTHON_UPGRADE_STEPS.md`

---

**创建时间**: 2026-02-09 14:35
