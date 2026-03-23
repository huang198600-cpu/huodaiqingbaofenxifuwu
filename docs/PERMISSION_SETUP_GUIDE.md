# 钉钉AI表格API权限配置指南

## 当前状态

✅ **网络连接已修复**
- hosts文件问题已通过IP直连方案解决
- API可以正常访问，不再出现连接错误

❌ **权限问题 (HTTP 403)**
- 错误: `forbidden.operationIllegal`
- 原因: 应用缺少"AI表格应用写权限"或operatorId没有表格访问权限

## 解决步骤

### 1. 检查应用权限

1. 登录 [钉钉开放平台](https://open.dingtalk.com)
2. 进入 **应用开发** → **企业内部应用**
3. 找到你的应用 (AppKey: `dingufmbc6k0gigbkosr`)
4. 点击进入应用详情
5. 进入 **权限管理** 页面
6. 搜索 "AI表格" 或 "notable"
7. 确保已勾选 **"AI表格应用写权限"**
8. 如果没有找到该权限，点击 **添加权限** 搜索添加

### 2. 发布应用

权限修改后需要重新发布应用：

1. 在应用详情页面，点击 **版本管理与发布**
2. 点击 **创建新版本**
3. 填写版本信息后点击 **保存**
4. 点击 **发布** 等待审核通过（通常即时生效）

### 3. 检查operatorId权限

operatorId (`dP6OnVOWaMzGzDaPVoawogiEiE`) 必须是AI表格的协作者：

1. 打开钉钉AI表格
2. 进入对应的表格 (BaseID: `P7QG4Yx2Jp66oLwzHeNNd5oAW9dEq3XD`)
3. 点击右上角 **协作** 或 **分享**
4. 检查operatorId对应的用户是否在协作者列表中
5. 如果不在，添加该用户为协作者

### 4. 使用API Explorer测试

1. 访问 [新增记录API文档](https://open.dingtalk.com/document/development/api-notable-insertrecords)
2. 点击 **API Explorer** 或 **在线调试**
3. 填入以下参数测试：
   - baseId: `P7QG4Yx2Jp66oLwzHeNNd5oAW9dEq3XD`
   - sheetIdOrName: `招标信息`
   - operatorId: `dP6OnVOWaMzGzDaPVoawogiEiE`
   - records: 添加一条测试记录
4. 点击 **执行** 查看结果

## 测试命令

配置完成后，运行以下命令测试：

```bash
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu"
PYTHONPATH="/Users/hr/claude code/huodaiqingbaofenxifuwu" python scripts/publish_to_dingtalk.py
```

## 当前配置信息

| 配置项 | 值 |
|--------|-----|
| AppKey | dingufmbc6k0gigbkosr |
| BaseID | P7QG4Yx2Jp66oLwzHeNNd5oAW9dEq3XD |
| SheetID/Name | 招标信息 |
| OperatorID | dP6OnVOWaMzGzDaPVoawogiEiE |
| 待推送数据 | 78条 |

## 可能的问题

### Q1: 找不到"AI表格应用写权限"

**A:** 这个权限可能不在基础权限列表中。尝试：
1. 搜索 "notable" 或 "表格"
2. 或者联系钉钉技术支持确认权限名称

### Q2: 权限已添加但仍然403

**A:** 检查：
1. 应用是否已发布（权限修改后需重新发布）
2. operatorId是否是表格协作者
3. 表格是否还存在（baseId是否有效）

### Q3: 无法添加operatorId为协作者

**A:** operatorId是unionId，需要：
1. 在钉钉通讯录中找到该用户
2. 通过姓名或邮箱添加为协作者

## 联系支持

如果以上步骤都无法解决问题，请：
1. 访问 [钉钉开发者社区](https://developers.dingtalk.com/)
2. 提交工单联系技术支持
3. 说明：调用AI表格新增记录API返回403 forbidden
