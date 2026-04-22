# 登高作业安全监管小程序系统设计方案

本文提供一套可落地的技术设计，用于通过微信小程序监管登高作业全过程，结合本地服务器、Qwen-VL 多模态分析、MySQL 数据存储与 Excel/照片导出能力。

## 1. 建设目标

- 以**班组**为单位管理登高作业。
- 班组成员信息录入后，关联微信账号，通过小程序登录。
- 围绕“作业票开具 → 开始作业 → 过程拍照分析 → 工完场清检查 → 监管确认闭环”形成全流程电子化监管。
- 照片与 AI 分析都在**本地自建服务器**完成，满足内网或数据不出厂要求。
- 服务器端保存完整作业记录（时间、照片、分析报告、告警、确认记录），并支持按月/自定义时间段统计和导出 Excel 及原始照片。

## 2. 总体架构

```text
[微信小程序]
    |
    | HTTPS (内网穿透/专线/VPN)
    v
[业务后端 API 服务]
    |-- MySQL（业务数据）
    |-- 本地文件存储（照片）
    |-- 报表服务（Excel）
    |-- 消息服务（企业微信/微信模板消息）
    |
    | 异步任务（消息队列）
    v
[Qwen-VL 分析服务（本地部署）]
    |
    v
[分析报告入库 + 风险回传监管人]
```

### 推荐技术栈

- 小程序：微信小程序原生 + TypeScript
- 后端：Python FastAPI / Java Spring Boot（二选一）
- 数据库：MySQL 8.x
- 缓存与队列：Redis + Celery/RQ（或 RabbitMQ）
- 对象存储：本地文件系统（按日期/作业单分层）或 MinIO（本地）
- AI：Qwen-VL 本地推理服务（HTTP API）
- 报表：Pandas + openpyxl（Python）或 EasyExcel（Java）

## 3. 核心业务流程（状态机）

### 3.1 作业状态定义

1. `DRAFT`：作业票草稿/已开具待开始
2. `IN_PROGRESS`：已开始登高作业
3. `WAITING_REVIEW`：作业完成，待工完场清检查
4. `REVIEWED`：工完场清已拍照并分析，待监管确认
5. `CLOSED`：监管确认完成闭环
6. `ABNORMAL`：存在重大风险，需复核或暂停

### 3.2 业务时序

1. 安全管理员创建作业票（关联班组、作业地点、风险等级、许可时间）。
   - 作业票编号支持“后填”：创建时可为空，待现场或审批后补录，并在补录后参与统计展示。
2. 班组负责人在小程序点击“开始登高作业”：
   - 记录 `start_time`。
   - 作业状态置为 `IN_PROGRESS`。
3. 作业过程中需上传 2~3 张现场照片：
   - 小程序上传至本地服务器。
   - 触发 Qwen-VL 分析（是否规范、是否存在安全隐患）。
   - 生成中文分析报告并推送监管人。
4. 监管人在作业完成后点击“登高作业完成”：
   - 记录 `end_time`。
   - 跳转“工完场清检查”页面。
5. 工完场清需拍照上传：
   - Qwen-VL 分析是否有遗漏工具/残留风险。
   - 报告反馈监管人。
6. 监管人确认无误后点击“确认闭环”：
   - 状态置 `CLOSED`。
   - 归档本次作业全量记录。

## 4. 功能模块设计

### 4.1 小程序端

- 登录与身份
  - 微信授权登录（`wx.login` + 服务端换取 `openid/unionid`）
  - 绑定班组成员（首次登录需管理员审核绑定）
- 作业票管理
  - 待开始/进行中/待确认/已完成列表
  - 作业票详情（地点、人员、风险提示、历史分析）
- 作业过程采集
  - “开始登高作业”按钮（防重复点击）
  - 过程照片上传（限制 2~3 张，支持重拍）
- 工完场清
  - “登高作业完成”按钮
  - 现场清理拍照上传（可要求至少 2 张）
- 消息中心
  - AI 告警、复核提醒、闭环通知
- 数据统计
  - 月度统计、时间段筛选
  - Excel 报表下载
  - 时间段照片打包导出（zip）

### 4.2 后端服务

- 用户与组织服务：班组、成员、角色、微信账号绑定
- 作业票服务：作业票 CRUD、状态流转、操作日志
- 媒体服务：照片上传、压缩、去重、存储路径管理
- AI 分析服务：调用 Qwen-VL，生成结构化与文本报告
- 告警服务：根据分析结果推送监管人
- 报表服务：统计聚合、Excel 生成、图片打包导出

### 4.3 Qwen-VL 分析策略

每张图片产出：

- 合规性评分（0~100）
- 风险标签（如：未系安全带、临边防护不足、工具散落）
- 风险等级（低/中/高）
- 中文描述（监管可直接阅读）
- 建议措施（立即整改项）

建议以“规则 + 大模型”混合：

- 规则层：关键 PPE（安全帽、安全带）缺失即高风险。
- 模型层：场景理解与描述补充，降低漏检。

## 5. 数据库设计（MySQL）

## 5.1 关键表

1. `team`（班组）
   - `id`, `name`, `leader_user_id`, `created_at`
2. `user`（人员）
   - `id`, `name`, `mobile`, `openid`, `role`, `team_id`, `status`
3. `work_permit`（登高作业票）
   - `id`, `permit_no`(nullable, 支持后填), `team_id`, `work_site`, `risk_level`, `status`, `planned_start`, `planned_end`, `start_time`, `end_time`, `closed_time`
4. `work_member`（作业参与人员）
   - `id`, `permit_id`, `user_id`, `duty`
5. `photo_record`（照片记录）
   - `id`, `permit_id`, `phase`(PROCESS/CLEANUP), `file_path`, `captured_at`, `uploaded_by`
6. `ai_report`（AI 分析报告）
   - `id`, `photo_id`, `model_name`, `score`, `risk_level`, `risk_tags`, `report_text`, `suggestion`, `created_at`
7. `alert_message`（告警消息）
   - `id`, `permit_id`, `receiver_user_id`, `alert_level`, `content`, `is_read`, `created_at`
8. `operation_log`（操作日志）
   - `id`, `permit_id`, `action`, `operator_id`, `operator_name`, `created_at`, `extra_json`

## 5.2 索引建议

- `work_permit(status, start_time)`：进行中/统计查询
- `work_permit(team_id, start_time)`：班组维度统计
- `photo_record(permit_id, phase)`：按阶段查询照片
- `ai_report(risk_level, created_at)`：风险统计

## 6. API 设计（示例）

- `POST /api/auth/wx-login`：微信登录
- `POST /api/permits`：创建作业票（`permit_no` 可空）
- `PATCH /api/permits/{id}/permit-no`：后填/修改作业票编号
- `POST /api/permits/{id}/start`：开始登高作业
- `POST /api/permits/{id}/photos`：上传过程照片
- `POST /api/permits/{id}/finish`：登记作业完成
- `POST /api/permits/{id}/cleanup-photos`：上传工完场清照片
- `POST /api/permits/{id}/confirm`：监管确认闭环
- `GET /api/reports/summary?from=...&to=...`：统计汇总
- `GET /api/reports/export-excel?from=...&to=...`：导出 Excel
- `GET /api/reports/export-photos?from=...&to=...`：导出照片 zip

## 7. 分析任务与消息回传

### 7.1 异步机制

1. 照片上传后写入 `photo_record`。
2. 投递分析任务到队列（包含 `photo_id`、`permit_id`）。
3. Worker 调用本地 Qwen-VL。
4. 结果写入 `ai_report`。
5. 若中高风险，创建 `alert_message` 并推送监管人。

### 7.2 推送通道

- 企业微信应用消息（推荐，稳定且适合组织场景）
- 微信订阅消息（需模板与触发场景合规）

## 8. Excel 报表设计

### 8.1 报表字段（按作业票）

- 作业票编号（允许为空，后填后参与统计展示）
- 班组
- 作业地点
- 开始时间/结束时间/时长
- 过程照片数量
- 工完场清照片数量
- 风险次数（低/中/高）
- 最高风险等级
- 是否闭环
- 监管确认人
- 确认时间

### 8.2 统计维度

- 按月趋势：作业次数、总时长、风险事件数量
- 按班组：违规率、闭环及时率
- 按风险标签：TOP 问题类型

## 9. 安全与合规

- 账号权限：RBAC（管理员/监管人/班组负责人/班组成员）
- 接口安全：JWT + 签名 + 访问频率限制
- 数据安全：
  - 照片本地存储加目录权限控制
  - 数据库定期备份（全量 + 增量）
  - 用户敏感数据（密码、手机号、姓名索引）以 MD5 形式入库（建议叠加盐值）
- 审计追踪：关键操作写 `operation_log`，支持追责

## 10. 部署建议（本地化）

- 服务器 A：业务后端 + MySQL + Redis
- 服务器 B（可同机）：Qwen-VL 推理服务（建议 GPU）
- 存储：
  - `/data/work-safety/photos/YYYY/MM/DD/...`
  - `/data/work-safety/exports/...`
- 备份：每日凌晨自动备份 DB 与照片索引

## 11. 里程碑实施计划

### 第一阶段（2~3 周）

- 完成登录、班组与人员管理
- 完成作业票创建、开始/完成时间记录
- 完成照片上传与本地存储

### 第二阶段（2 周）

- 接入 Qwen-VL 本地分析
- 上线风险推送与监管确认闭环
- 完成工完场清检查流程

### 第三阶段（1~2 周）

- 实现统计看板、Excel 导出、照片按时间导出
- 压测与权限安全加固

## 12. 可直接落地的验收标准

- 每张作业票都能追溯：谁在何时开始、何时完成、谁确认闭环。
- 作业过程至少 2 张照片，工完场清至少 2 张照片。
- 每张照片均有 AI 中文分析报告并可追溯到图片。
- 中高风险可在 1 分钟内推送到监管人。
- 可按月及自定义时间段导出 Excel 与照片包。

---

如需，我可以在下一步继续输出：

1) 可直接开发的数据库建表 SQL；
2) FastAPI 版本接口代码骨架；
3) Qwen-VL 调用 prompt 模板（过程检查/工完场清两套）。

## 13. 已补充的下一步交付物

- 数据库建表 SQL：`sql/schema.sql`
- FastAPI 接口骨架（已接入 SQLAlchemy 持久化）：`backend/app/main.py`
- Qwen-VL Prompt 模板：`prompts/qwen_vl_prompts.md`

## 14. 网页端监管界面（新增）

- 前端原型：`web/index.html`
- 角色划分：
  - 超级管理员：管理用户及权限，查看全公司作业
  - 管理员：查看/编辑/导出本班组作业
  - 普通用户：仅查看全公司进行中的作业
- 后端接口权限约定：`backend/contracts/web_portal_api.md`
