# 招标数据收集指南

## 数据来源优先级

### ⭐ 优先级 1：企业官网（最高优先级）

**优势：**
- ✅ 信息准确可靠
- ✅ 联系方式真实有效
- ✅ 更新及时
- ✅ 不受第三方平台限制

**收集方法：**
1. 访问企业官网的"招标采购"、"供应商"等栏目
2. 常见路径：
   - `www.xxx.com/tender`
   - `www.xxx.com/supplier`
   - `www.xxx.com/procurement`
   - `www.xxx.com/bidding`

**示例企业官网招标页面：**
- 比亚迪: `www.byd.com` (招标采购)
- 格力: `www.gree.com` (供应商平台)
- 美的: `www.midea.com` (招标采购)
- 海尔: `www.haier.com` (全球供应商)
- 三一重工: `www.sanygroup.com` (招标公告)
- 迈瑞: `www.mindray.com` (采购信息)

---

### ⭐ 优先级 2：正规招标网站（排除 yfbzb.com）

**推荐网站：**
1. **中国政府采购网** (www.ccgp.gov.cn)
2. **千里马招标网** (www.qianlima.com)
3. **东方招标网** (www.cnbid.info)
4. **各省市招标公共服务平台**

**注意：**
- ⚠️ 禁止使用 yfbzb.com
- ⚠️ 遵守网站 robot.txt 规则
- ⚠️ 设置合理请求间隔（≥2秒）
- ⚠️ 使用明确的 User-Agent

---

## 数据收集流程

### 方式 1：从官网手动收集（推荐）

1. 访问企业官网招标页面
2. 查找物流相关招标信息
3. 记录以下信息：
   ```
   标题: 【招标】xxx国际物流服务采购项目
   公司名称: xxx股份有限公司
   行业: automotive/manufacturing/logistics/其他
   发布日期: 2026-02-09
   截止日期: 2026-03-15
   描述: 详细需求描述
   联系方式: 联系人 电话
   来源网址: 官网招标详情页URL
   ```

4. 将信息录入 CSV 文件
5. 导入数据库

### 方式 2：使用 CSV 批量导入

```bash
# 1. 编辑 CSV 文件
vi official_websites_tenders.csv

# 2. 导入数据库
python3 scripts/collect_real_tenders_v2.py csv official_websites_tenders.csv
```

---

## CSV 文件格式

### 必填字段

| 字段名 | 说明 | 示例 |
|--------|------|------|
| 标题 | 招标项目完整标题 | 【招标】比亚迪股份有限公司国际物流服务采购项目 |
| 公司名称 | 招标单位全称 | 比亚迪股份有限公司 |
| 行业 | 行业分类 | automotive |
| 发布日期 | YYYY-MM-DD | 2026-02-09 |
| 截止日期 | YYYY-MM-DD | 2026-03-15 |
| 描述 | 招标项目详细描述 | 新能源汽车出口国际物流服务，包括海运、空运 |
| 联系方式 | 联系人电话 | 比亚迪采购部 0755-89888888 |
| 来源网址 | 官网招标详情页URL | https://www.byd.com/tender/20260209 |

### 行业分类

| 行业代码 | 行业名称 | 说明 |
|----------|----------|------|
| automotive | 汽车 | 整车、汽车零部件 |
| manufacturing | 制造业 | 机械、设备、电器 |
| logistics | 物流 | 物流企业、仓储 |
| furniture | 家具 | 家具制造 |
| healthcare | 医疗 | 医疗器械、医药 |
| energy | 能源 | 电力、煤炭、新能源 |
| construction | 建筑 | 建筑、工程 |
| new_energy | 新能源 | 光伏、风电 |
| other | 其他 | 其他行业 |

---

## 示例数据

### 官网数据示例

```csv
标题,公司名称,行业,发布日期,截止日期,描述,联系方式,来源网址
【招标】比亚迪股份有限公司2026年出口物流服务招标,比亚迪股份有限公司,automotive,2026-02-09,2026-03-15,新能源汽车出口国际物流服务，包括海运、空运，年运输量约10万吨。,比亚迪供应链管理部 0755-89888888,https://www.byd.com/tender/20260209
【招标】格力电器股份有限公司国际货运代理招标,格力电器股份有限公司,manufacturing,2026-02-08,2026-03-10,空调器出口一带一路国家，需要海运服务，年运输量约5000个集装箱。,格力国际物流 0756-34567890,https://www.gree.com/supplier/tender/20260208
【招标】三一重工股份有限公司全球物流项目招标,三一重工股份有限公司,manufacturing,2026-02-07,2026-03-08,工程机械出口全球的物流服务，包括超大件设备运输。,三一重工国际采购部 0731-87654321,https://www.sanygroup.com/tender/20260207
【招标】顾家家居股份有限公司出口欧美物流服务招标,顾家家居股份有限公司,furniture,2026-02-08,2026-03-20,沙发、床垫等家具产品出口欧美的海运服务，包括集装箱运输、海外仓储、配送上门。,顾家家居物流部 0571-88888888,https://www.kuka.com/tender/2026-export-logistics
【招标】迈瑞医疗国际股份有限公司物流服务采购,迈瑞医疗国际股份有限公司,healthcare,2026-02-08,2026-03-25,医疗设备出口全球150多个国家的物流服务，需要具备医疗器械运输资质和冷链运输能力。,迈瑞医疗供应链 0755-26788888,https://www.mindray.com/tender/2026-global
```

---

## 质量检查标准

### ✅ 优质数据标准

1. **来源可信**
   - ✅ 来自企业官网（优先级最高）
   - ✅ 来自正规招标网站
   - ❌ 不采信 yfbzb.com

2. **信息完整**
   - ✅ 包含完整联系方式（电话号码）
   - ✅ 包含有效网址链接
   - ✅ 描述清晰详细
   - ✅ 有明确的截止日期

3. **格式规范**
   - ✅ 标题以"【招标】"开头
   - ✅ 行业分类准确
   - ✅ 日期格式正确（YYYY-MM-DD）
   - ✅ 电话号码格式规范

### ❌ 问题数据示例

```
❌ 联系方式: 吉利华中基地（缺少电话）
❌ 来源网址: https://m.yfbzb.com/...（禁用网站）
❌ 描述: 招标项目（描述过于简单）
❌ 截止日期: 未设置（缺少关键信息）
```

---

## 常用企业官网招标页面

### 汽车行业
- 比亚迪: www.byd.com → 招标采购
- 吉利: www.geely.com → 供应商平台
- 长城: www.gwm.com.cn → 招标公告
- 奇瑞: www.chery.cn → 采购信息

### 制造业
- 格力: www.gree.com → 供应商平台
- 美的: www.midea.com → 招标采购
- 海尔: www.haier.com → 全球供应商
- 三一重工: www.sanygroup.com → 招标公告
- 中联重科: www.zoomlion.com → 采购信息

### 家具行业
- 顾家家居: www.kuka.com → 招标采购
- 敏华控股: www.manwahholdings.com → 供应商平台

### 医疗行业
- 迈瑞: www.mindray.com → 采购信息
- 鱼跃: www.yuwell.com → 招标公告

### 能源行业
- 国家能源: www.chng.com.cn → 招标采购
- 华能: www.chng.com.cn → 供应商平台

---

## 工具使用

### 数据质量检查
```bash
python3 scripts/check_data_quality.py
```

### 数据导入
```bash
python3 scripts/collect_real_tenders_v2.py csv filename.csv
```

### 推送到钉钉群
```bash
python3 scripts/push_to_dingtalk_group.py
```

### 删除特定网站数据
```bash
python3 scripts/remove_yfbzb_data.py
```

---

## 注意事项

1. **数据真实性**
   - 优先采用官网数据
   - 核实联系方式真实性
   - 验证网址可访问性

2. **爬虫规范**
   - 遵守 robot.txt
   - 设置合理请求间隔
   - 使用明确 User-Agent

3. **数据更新**
   - 定期更新招标信息
   - 及时删除过期数据
   - 维护数据质量

---

**文档版本**: v1.0
**更新日期**: 2026-02-09
**维护**: 货代招标监控系统
