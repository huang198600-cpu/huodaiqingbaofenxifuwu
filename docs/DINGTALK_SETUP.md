# 钉钉AI表格集成配置指南

## 1. 获取AI表格ID (baseId)

1. 打开您的钉钉AI表格
2. 从URL中获取 `baseId`：

   ```
   https://alidocs.dingtalk.com/i/nodes/{baseId}/...
   ```

   例如：如果URL是 `https://alidocs.dingtalk.com/i/nodes/P7QG4Yx2Jp66oLwzHeNNd5oAW9dEq3XD/...`
   那么 `baseId` 就是 `P7QG4Yx2Jp66oLwzHeNNd5oAW9dEq3XD`

## 2. 创建数据表并设置字段

在您的AI表格中创建一个数据表（或使用现有的），并添加以下字段：

| 字段名称 | 字段类型 | 说明 |
|---------|---------|------|
| 标题 | 文本 | 招标标题 |
| 公司名称 | 文本 | 发布公司名称 |
| 行业 | 单选 | new_energy, pv, automotive, furniture |
| 数据源 | 单选 | manual, 1688, jd, tmall, official |
| 发布日期 | 日期 | YYYY-MM-DD格式 |
| 截止日期 | 日期 | YYYY-MM-DD格式 |
| 描述 | 文本 | 招标描述 |
| 联系方式 | 文本 | 联系信息 |
| 来源URL | 文本 | 原始URL |
| 创建时间 | 文本 | 数据创建时间 |

## 3. 获取数据表ID或名称

- **使用数据表名称**（推荐）：直接使用数据表的名称，如 "招标信息"
- **使用数据表ID**：可以通过钉钉API获取

## 4. 更新环境配置

编辑 `.env` 文件，填入正确的值：

```env
DINGTALK_APP_KEY=dingufmbc6k0gigbkosr
DINGTALK_APP_SECRET=-COeOlqnMNOXwn-aIwbEjOScfBC-R-A_dAt7NWnv5A18lktczSCgNc0qjBTho8w6
DINGTALK_SPREADSHEET_BASE_ID=你的baseId
DINGTALK_SHEET_ID_OR_NAME=招标信息
```

## 5. 验证配置

运行测试脚本验证配置是否正确：

```bash
python scripts/test_dingtalk_connection.py
```

## 6. 推送数据

配置验证通过后，可以运行推送脚本：

```bash
python scripts/publish_to_dingtalk.py
```

## API参考

- **新增记录API**: [https://open.dingtalk.com/document/development/api-notable-insertrecords](https://open.dingtalk.com/document/development/api-notable-insertrecords)
- **获取所有数据表**: [https://open.dingtalk.com/document/development/api-notable-getallsheets](https://open.dingtalk.com/document/development/api-notable-getallsheets)

## 常见问题

### Q: 如何获取数据表ID？
A: 可以通过调用"获取所有数据表"API获取，或者直接使用数据表名称。

### Q: API调用失败怎么办？
A: 检查以下几点：
1. App Key和App Secret是否正确
2. baseId是否正确
3. 应用是否有AI表格写权限
4. 数据表名称是否正确

### Q: 字段名称不匹配怎么办？
A: 请确保钉钉表格中的字段名称与代码中的字段名称一致（标题、公司名称、行业等）。

---

**文档更新时间**: 2026-02-04
