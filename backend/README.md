# FastAPI 骨架（已接入数据库）

## 启动

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# 默认使用 sqlite:///./work_safety.db
uvicorn app.main:app --reload --port 8000
```

> 生产环境请设置 `DATABASE_URL` 指向 MySQL，例如：
> `mysql+pymysql://user:password@127.0.0.1:3306/work_safety?charset=utf8mb4`

## 已提供接口（示例）

- `POST /api/permits` 创建作业票（`permit_no` 可为空）
- `GET /api/permits/{permit_id}` 查询作业票
- `PATCH /api/permits/{permit_id}/permit-no` 后填作业票编号
- `POST /api/permits/{permit_id}/start` 开始作业
- `POST /api/permits/{permit_id}/finish` 作业完成
- `POST /api/permits/{permit_id}/confirm` 监管确认
- `GET /api/reports/summary` 作业统计汇总（支持 `start_at`/`end_at`）
- `GET /api/web/ongoing` 网页端实时进行中作业
- `GET /api/web/permits` 网页端按角色/时间查询作业
- `GET /api/web/export/report` 网页端报表导出任务
- `GET /api/web/export/photos` 网页端照片导出任务
- `GET /api/web/users` 超级管理员查询用户
- `POST /api/web/users` 超级管理员创建用户（MD5 入库）
- `PATCH /api/web/users/{user_id}/role` 超级管理员修改角色
- `PUT /api/web/users/{user_id}` 超级管理员更新用户角色/班组/状态
- `POST /api/web/users/{user_id}/reset-password` 超级管理员重置密码
- `GET /api/web/audit-logs` 超级管理员查看审计日志
- `POST /api/auth/login` 账号密码登录获取 token
- `GET /api/auth/me` token 自检
- `POST /api/photos/upload` 上传照片（base64 原型接口）
- `GET /api/photos` 查询照片记录
- `POST /api/ai/analyze-photo` 触发单张照片 AI 分析
- `GET /api/ai/reports` 查询 AI 分析报告
- `POST /api/ai/tasks` 提交 AI 异步分析任务
- `POST /api/ai/tasks/process-one` 处理一个待分析任务
- `GET /api/ai/tasks` 查询任务队列
- `GET /api/alerts` 查询风险告警
- `POST /api/alerts/{alert_id}/read` 告警标记已读
- `GET /api/web/settings` 查询云端/本地 AI 设置（SUPER_ADMIN）
- `PUT /api/web/settings` 更新云端/本地 AI 设置（SUPER_ADMIN）

## 测试

```bash
cd backend
pytest -q
```

> 若环境无法联网安装依赖，可先执行 `python -m compileall app` 做基础语法校验。

## 下一步（已实现）

已新增月度统计导出脚本（CSV 可直接用 Excel 打开）：

```bash
cd backend
python scripts/generate_monthly_report.py --db ./work_safety.db --month 2026-03 --out ./exports/2026-03.csv
```

已新增照片按时间段导出 zip 脚本：

```bash
cd backend
python scripts/export_photos_by_range.py \
  --db ./work_safety.db \
  --start "2026-03-01 00:00:00" \
  --end "2026-03-31 23:59:59" \
  --out ./exports/2026-03-photos.zip
```

已新增按角色查询作业票联调脚本：

```bash
cd backend
python scripts/query_permits_by_role.py \
  --db ./work_safety.db \
  --role ADMIN \
  --team-id 1 \
  --start "2026-03-01 00:00:00" \
  --end "2026-03-31 23:59:59"
```

## 用户数据加密（MD5）

- 工具函数：`app/security.py`
- 建议入库字段：`password_md5`、`mobile_md5`、`name_md5`（见 `sql/schema.sql`）
- 本地初始化三类网页登录账号：

```bash
cd backend
python scripts/bootstrap_users.py --db ./work_safety.db
```

## 安全校验（防注入）

- 所有 SQL 查询均使用参数化占位符（`?`）避免拼接 SQL。
- 新增输入校验器 `app/validators.py`：账号格式白名单、角色白名单。

## 审计日志（新增）

- 关键管理动作会写入 `audit_log`（如用户创建、角色变更）。
- 导出审计日志：

```bash
cd backend
python scripts/export_audit_logs.py --db ./work_safety.db --out ./exports/audit.csv --limit 1000
```

## 云端接口设置（新增）

- 支持在网页端设置中切换：`ai_mode=local|cloud`
- 支持配置千问云端参数：`qwen_api_base`、`qwen_api_key`、`qwen_model`
- 设置接口：
  - `GET /api/web/settings?role=SUPER_ADMIN`
  - `PUT /api/web/settings?role=SUPER_ADMIN`
