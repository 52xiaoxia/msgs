# 网页端接口与权限约定

## 角色

- `SUPER_ADMIN`：管理用户和权限；查看全公司所有作业。
- `ADMIN`：查看/编辑/导出本班组作业。
- `USER`：仅查看全公司进行中的作业。

## 接口

1) `GET /api/web/ongoing`
- 权限：`SUPER_ADMIN | ADMIN | USER`
- 说明：返回全公司 `IN_PROGRESS` 作业。

2) `GET /api/web/permits?start_at=...&end_at=...`
- 权限：`SUPER_ADMIN | ADMIN`
- 说明：
  - `SUPER_ADMIN` 返回全公司时间范围数据；
  - `ADMIN` 仅返回本班组时间范围数据。

3) `GET /api/web/export/report?start_at=...&end_at=...`
- 权限：`SUPER_ADMIN | ADMIN`
- 说明：导出报表（Excel/CSV）。

4) `GET /api/web/export/photos?start_at=...&end_at=...`
- 权限：`SUPER_ADMIN | ADMIN`
- 说明：导出照片 zip。

5) `GET /api/web/users`
- 权限：`SUPER_ADMIN`
- 说明：用户列表（支持 `filter_role/status/keyword/limit/offset` 过滤分页）。

6) `PATCH /api/web/users/{id}/role`
- 权限：`SUPER_ADMIN`
- 说明：修改用户角色。

7) `POST /api/web/users`
- 权限：`SUPER_ADMIN`
- 说明：创建用户时需提交 `account`、`password`、`mobile`，后端入库前转换为 `password_md5`、`mobile_md5`（可带盐）。

8) `PUT /api/web/users/{id}`
- 权限：`SUPER_ADMIN`
- 说明：更新用户角色/班组/状态（`ACTIVE | DISABLED`）。

9) `POST /api/web/users/{id}/reset-password`
- 权限：`SUPER_ADMIN`
- 说明：重置目标用户密码。

10) `GET /api/web/audit-logs?limit=100`
- 权限：`SUPER_ADMIN`
- 说明：查看关键操作审计日志（用户创建、角色变更、导出触发等）。

11) `GET /api/web/settings`
- 权限：`SUPER_ADMIN`
- 说明：获取 AI 模式与千问云端配置。

12) `PUT /api/web/settings`
- 权限：`SUPER_ADMIN`
- 说明：更新 AI 模式（local/cloud）与千问云端配置（api_base/api_key/model）。

13) `POST /api/ai/tasks`
- 权限：`SUPER_ADMIN | ADMIN`
- 说明：提交照片 AI 异步分析任务。

14) `POST /api/ai/tasks/process-one`
- 权限：`SUPER_ADMIN | ADMIN`
- 说明：消费一个待处理任务并写入 AI 报告。

15) `GET /api/ai/tasks`
- 权限：`SUPER_ADMIN | ADMIN`
- 说明：查看任务队列状态。

16) `GET /api/alerts`
- 权限：`SUPER_ADMIN | ADMIN`
- 说明：查看风险告警（支持 unread_only 过滤）。

17) `POST /api/alerts/{id}/read`
- 权限：`SUPER_ADMIN | ADMIN`
- 说明：将告警标记为已读。
