from collections.abc import Generator
from datetime import datetime
import sqlite3

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from .audit_service import init_audit_table, list_events, log_event
from .alert_service import create_alert, init_alert_table, list_alerts, mark_read
from .ai_service import analyze_photo_with_settings, init_ai_table, list_ai_reports, save_ai_report
from .auth_service import issue_token, verify_token
from .crud import PermitCRUD
from .database import Base, DATABASE_URL, SessionLocal, engine
from .photo_service import init_photo_table, list_photos, save_photo_from_base64
from .rbac import Role, SessionUser
from .schemas import (
    ActionResponse,
    AIAnalyzeRequest,
    AIReportRead,
    AITaskCreate,
    AITaskRead,
    AlertRead,
    ExportResponse,
    LoginRequest,
    LoginResponse,
    PhotoRead,
    PhotoUploadRequest,
    PermitCreate,
    PermitNoUpdate,
    PermitRead,
    SummaryResponse,
    SettingsRead,
    SettingsUpdate,
    WebUserCreate,
    WebUserPasswordReset,
    WebUserRead,
    WebUserUpdate,
    WebUserRoleUpdate,
    WebPermitRead,
)
from .settings_service import get_settings, update_settings
from .task_service import enqueue_task, init_task_table, list_tasks, mark_done, pick_pending_task
from .user_service import create_user, get_user_by_id, init_user_table, list_users, reset_password, update_user, update_user_role
from .user_service import authenticate_user
from .web_portal_service import PermitItem, can_export, query_ongoing_companywide, query_permits_for_user

app = FastAPI(title="登高作业安全监管 API", version="0.2.0")


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/permits", response_model=PermitRead)
def create_permit(payload: PermitCreate, db: Session = Depends(get_db)) -> PermitRead:
    return PermitCRUD.create(db, payload)


@app.get("/api/permits/{permit_id}", response_model=PermitRead)
def get_permit(permit_id: int, db: Session = Depends(get_db)) -> PermitRead:
    permit = PermitCRUD.get(db, permit_id)
    if not permit:
        raise HTTPException(status_code=404, detail=f"permit {permit_id} not found")
    return permit


@app.patch("/api/permits/{permit_id}/permit-no", response_model=PermitRead)
def update_permit_no(
    permit_id: int, payload: PermitNoUpdate, db: Session = Depends(get_db)
) -> PermitRead:
    permit = PermitCRUD.get(db, permit_id)
    if not permit:
        raise HTTPException(status_code=404, detail=f"permit {permit_id} not found")
    return PermitCRUD.update_permit_no(db, permit, payload.permit_no)


@app.post("/api/permits/{permit_id}/start", response_model=PermitRead)
def start_permit(permit_id: int, db: Session = Depends(get_db)) -> PermitRead:
    permit = PermitCRUD.get(db, permit_id)
    if not permit:
        raise HTTPException(status_code=404, detail=f"permit {permit_id} not found")
    return PermitCRUD.start(db, permit)


@app.post("/api/permits/{permit_id}/finish", response_model=PermitRead)
def finish_permit(permit_id: int, db: Session = Depends(get_db)) -> PermitRead:
    permit = PermitCRUD.get(db, permit_id)
    if not permit:
        raise HTTPException(status_code=404, detail=f"permit {permit_id} not found")
    return PermitCRUD.finish(db, permit)


@app.post("/api/permits/{permit_id}/confirm", response_model=ActionResponse)
def confirm_permit(permit_id: int, db: Session = Depends(get_db)) -> ActionResponse:
    permit = PermitCRUD.get(db, permit_id)
    if not permit:
        raise HTTPException(status_code=404, detail=f"permit {permit_id} not found")
    PermitCRUD.confirm(db, permit)
    return ActionResponse(message="监管确认完成")


@app.get("/api/reports/summary", response_model=SummaryResponse)
def report_summary(
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    db: Session = Depends(get_db),
) -> SummaryResponse:
    return PermitCRUD.summary(db, start_at=start_at, end_at=end_at)


@app.get("/api/web/ongoing", response_model=list[WebPermitRead])
def web_ongoing(db: Session = Depends(get_db)) -> list[WebPermitRead]:
    permits = PermitCRUD.list_permits(db, status="IN_PROGRESS")
    items = [
        PermitItem(p.permit_no or "", p.team_id, p.status, p.start_time)
        for p in permits
    ]
    ongoing = query_ongoing_companywide(items)
    return [
        WebPermitRead(
            permit_no=p.permit_no,
            team_id=p.team_id,
            status=p.status,
            start_time=p.start_time,
        )
        for p in ongoing
    ]


@app.get("/api/web/permits", response_model=list[WebPermitRead])
def web_permits(
    role: Role,
    team_id: int | None = None,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    db: Session = Depends(get_db),
) -> list[WebPermitRead]:
    session_user = SessionUser(user_id=0, role=role, team_id=team_id)
    permits = PermitCRUD.list_permits(db, start_at=start_at, end_at=end_at)
    items = [PermitItem(p.permit_no or "", p.team_id, p.status, p.start_time) for p in permits]
    filtered = query_permits_for_user(session_user, items, start_at=start_at, end_at=end_at)
    return [
        WebPermitRead(
            permit_no=p.permit_no,
            team_id=p.team_id,
            status=p.status,
            start_time=p.start_time,
        )
        for p in filtered
    ]


@app.get("/api/web/export/report", response_model=ExportResponse)
def web_export_report(role: Role, team_id: int | None = None) -> ExportResponse:
    if not can_export(SessionUser(user_id=0, role=role, team_id=team_id)):
        raise HTTPException(status_code=403, detail="no export permission")
    return ExportResponse(message="报表导出任务已创建", path="/exports/report.xlsx")


@app.get("/api/web/export/photos", response_model=ExportResponse)
def web_export_photos(role: Role, team_id: int | None = None) -> ExportResponse:
    if not can_export(SessionUser(user_id=0, role=role, team_id=team_id)):
        raise HTTPException(status_code=403, detail="no export permission")
    return ExportResponse(message="照片导出任务已创建", path="/exports/photos.zip")


def _sqlite_db_path() -> str:
    # 仅支持 sqlite 连接串，MySQL 场景建议迁移为 ORM User 模型。
    if not DATABASE_URL.startswith("sqlite:///"):
        raise HTTPException(status_code=500, detail="user api requires sqlite in this prototype")
    return DATABASE_URL.replace("sqlite:///", "", 1)


def _audit(action: str, operator: str, target: str, detail: str = "") -> None:
    try:
        conn = sqlite3.connect(_sqlite_db_path())
        init_audit_table(conn)
        log_event(conn, action=action, operator=operator, target=target, detail=detail)
        conn.close()
    except Exception:
        # 审计不影响主流程
        pass


@app.get("/api/web/users", response_model=list[WebUserRead])
def web_list_users(
    role: Role,
    filter_role: str | None = None,
    status: str | None = None,
    keyword: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[WebUserRead]:
    if role != Role.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="only super admin can list users")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_user_table(conn)
        users = list_users(conn, role=filter_role, status=status, keyword=keyword, limit=limit, offset=offset)
        _audit("LIST_USERS", operator=role.value, target="user:*")
        return [WebUserRead(id=u.id, account=u.account, role=u.role, team_id=u.team_id, status=u.status, created_at=u.created_at) for u in users]
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        conn.close()


@app.post("/api/web/users", response_model=WebUserRead)
def web_create_user(operator_role: Role, payload: WebUserCreate) -> WebUserRead:
    if operator_role != Role.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="only super admin can create users")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_user_table(conn)
        try:
            user_id = create_user(
                conn,
                account=payload.account,
                password=payload.password,
                mobile=payload.mobile,
                name=payload.name,
                role=payload.role,
                team_id=payload.team_id,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _audit("CREATE_USER", operator=operator_role.value, target=f"user:{payload.account}", detail=payload.role)
        rec = get_user_by_id(conn, user_id)
        if not rec:
            raise HTTPException(status_code=500, detail="user create failed")
        return WebUserRead(id=rec.id, account=rec.account, role=rec.role, team_id=rec.team_id, status=rec.status, created_at=rec.created_at)
    finally:
        conn.close()


@app.patch("/api/web/users/{user_id}/role", response_model=ActionResponse)
def web_update_user_role(user_id: int, operator_role: Role, payload: WebUserRoleUpdate) -> ActionResponse:
    if operator_role != Role.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="only super admin can update role")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_user_table(conn)
        try:
            update_user_role(conn, user_id=user_id, role=payload.role)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _audit("UPDATE_USER_ROLE", operator=operator_role.value, target=f"user:{user_id}", detail=payload.role)
        return ActionResponse(message="角色更新成功")
    finally:
        conn.close()


@app.put("/api/web/users/{user_id}", response_model=ActionResponse)
def web_update_user(user_id: int, operator_role: Role, payload: WebUserUpdate) -> ActionResponse:
    if operator_role != Role.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="only super admin can update users")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_user_table(conn)
        try:
            update_user(conn, user_id=user_id, role=payload.role, team_id=payload.team_id, status=payload.status)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _audit("UPDATE_USER", operator=operator_role.value, target=f"user:{user_id}", detail=f"{payload.role}/{payload.status}")
        return ActionResponse(message="用户信息更新成功")
    finally:
        conn.close()


@app.post("/api/web/users/{user_id}/reset-password", response_model=ActionResponse)
def web_reset_user_password(user_id: int, operator_role: Role, payload: WebUserPasswordReset) -> ActionResponse:
    if operator_role != Role.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="only super admin can reset password")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_user_table(conn)
        try:
            reset_password(conn, user_id=user_id, new_password=payload.new_password)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _audit("RESET_PASSWORD", operator=operator_role.value, target=f"user:{user_id}")
        return ActionResponse(message="密码重置成功")
    finally:
        conn.close()


@app.get("/api/web/audit-logs")
def web_audit_logs(role: Role, limit: int = 100) -> list[dict]:
    if role != Role.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="only super admin can view audit logs")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_audit_table(conn)
        events = list_events(conn, limit=min(max(limit, 1), 500))
        return [
            {
                "id": e.id,
                "action": e.action,
                "operator": e.operator,
                "target": e.target,
                "created_at": e.created_at,
            }
            for e in events
        ]
    finally:
        conn.close()


@app.post("/api/auth/login", response_model=LoginResponse)
def auth_login(payload: LoginRequest) -> LoginResponse:
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_user_table(conn)
        try:
            user = authenticate_user(conn, payload.account, payload.password)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not user:
            raise HTTPException(status_code=401, detail="invalid credentials")
        token = issue_token(
            {"user_id": user.id, "account": user.account, "role": user.role, "team_id": user.team_id},
            ttl_seconds=3600 * 8,
        )
        _audit("LOGIN", operator=user.account, target="auth")
        return LoginResponse(token=token, role=user.role, account=user.account)
    finally:
        conn.close()


@app.get("/api/auth/me")
def auth_me(token: str) -> dict:
    try:
        payload = verify_token(token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return payload


@app.post("/api/photos/upload", response_model=PhotoRead)
def upload_photo(payload: PhotoUploadRequest, operator_role: Role = Role.ADMIN) -> PhotoRead:
    if operator_role not in {Role.SUPER_ADMIN, Role.ADMIN}:
        raise HTTPException(status_code=403, detail="no upload permission")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_photo_table(conn)
        try:
            rec = save_photo_from_base64(
                conn,
                permit_id=payload.permit_id,
                phase=payload.phase,
                filename=payload.filename,
                content_base64=payload.content_base64,
                root_dir="./data/photos",
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _audit("UPLOAD_PHOTO", operator=operator_role.value, target=f"permit:{payload.permit_id}", detail=payload.phase)
        return PhotoRead(
            id=rec.id,
            permit_id=rec.permit_id,
            phase=rec.phase,
            file_path=rec.file_path,
            created_at=rec.created_at,
        )
    finally:
        conn.close()


@app.get("/api/photos", response_model=list[PhotoRead])
def query_photos(permit_id: int | None = None, limit: int = 100, role: Role = Role.ADMIN) -> list[PhotoRead]:
    if role not in {Role.SUPER_ADMIN, Role.ADMIN, Role.USER}:
        raise HTTPException(status_code=403, detail="no view permission")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_photo_table(conn)
        rows = list_photos(conn, permit_id=permit_id, limit=min(max(limit, 1), 500))
        return [
            PhotoRead(
                id=r.id,
                permit_id=r.permit_id,
                phase=r.phase,
                file_path=r.file_path,
                created_at=r.created_at,
            )
            for r in rows
        ]
    finally:
        conn.close()


@app.post("/api/ai/analyze-photo", response_model=AIReportRead)
def ai_analyze_photo(payload: AIAnalyzeRequest, role: Role = Role.ADMIN) -> AIReportRead:
    if role not in {Role.SUPER_ADMIN, Role.ADMIN}:
        raise HTTPException(status_code=403, detail="no analyze permission")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_ai_table(conn)
        s = get_settings(conn)
        risk_level, report_text, suggestion = analyze_photo_with_settings(
            payload.file_path,
            payload.phase,
            ai_mode=s.ai_mode,
            qwen_api_base=s.qwen_api_base,
            qwen_api_key=s.qwen_api_key,
            qwen_model=s.qwen_model,
        )
        rec = save_ai_report(
            conn,
            photo_id=payload.photo_id,
            risk_level=risk_level,
            report_text=report_text,
            suggestion=suggestion,
        )
        if risk_level in {"HIGH", "MEDIUM"}:
            init_alert_table(conn)
            create_alert(conn, level=risk_level, content=f"照片{payload.photo_id}分析风险：{risk_level}")
        _audit("AI_ANALYZE", operator=role.value, target=f"photo:{payload.photo_id}", detail=risk_level)
        return AIReportRead(
            id=rec.id,
            photo_id=rec.photo_id,
            risk_level=rec.risk_level,
            report_text=rec.report_text,
            suggestion=rec.suggestion,
            created_at=rec.created_at,
        )
    finally:
        conn.close()


@app.get("/api/ai/reports", response_model=list[AIReportRead])
def ai_reports(photo_id: int | None = None, limit: int = 100, role: Role = Role.ADMIN) -> list[AIReportRead]:
    if role not in {Role.SUPER_ADMIN, Role.ADMIN, Role.USER}:
        raise HTTPException(status_code=403, detail="no view permission")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_ai_table(conn)
        rows = list_ai_reports(conn, photo_id=photo_id, limit=min(max(limit, 1), 500))
        return [
            AIReportRead(
                id=r.id,
                photo_id=r.photo_id,
                risk_level=r.risk_level,
                report_text=r.report_text,
                suggestion=r.suggestion,
                created_at=r.created_at,
            )
            for r in rows
        ]
    finally:
        conn.close()


@app.get("/api/web/settings", response_model=SettingsRead)
def web_get_settings(role: Role) -> SettingsRead:
    if role != Role.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="only super admin can view settings")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        s = get_settings(conn)
        return SettingsRead(
            ai_mode=s.ai_mode,
            qwen_api_base=s.qwen_api_base,
            qwen_api_key=s.qwen_api_key,
            qwen_model=s.qwen_model,
        )
    finally:
        conn.close()


@app.put("/api/web/settings", response_model=ActionResponse)
def web_update_settings(payload: SettingsUpdate, role: Role) -> ActionResponse:
    if role != Role.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="only super admin can update settings")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        update_settings(
            conn,
            ai_mode=payload.ai_mode,
            qwen_api_base=payload.qwen_api_base,
            qwen_api_key=payload.qwen_api_key,
            qwen_model=payload.qwen_model,
        )
        _audit("UPDATE_SETTINGS", operator=role.value, target="system:settings", detail=payload.ai_mode)
        return ActionResponse(message="设置更新成功")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        conn.close()

@app.post("/api/ai/tasks", response_model=AITaskRead)
def ai_enqueue_task(payload: AITaskCreate, role: Role = Role.ADMIN) -> AITaskRead:
    if role not in {Role.SUPER_ADMIN, Role.ADMIN}:
        raise HTTPException(status_code=403, detail="no enqueue permission")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_task_table(conn)
        t = enqueue_task(conn, photo_id=payload.photo_id, file_path=payload.file_path, phase=payload.phase)
        _audit("AI_TASK_ENQUEUE", operator=role.value, target=f"photo:{payload.photo_id}", detail=payload.phase)
        return AITaskRead(id=t.id, photo_id=t.photo_id, file_path=t.file_path, phase=t.phase, status=t.status, created_at=t.created_at)
    finally:
        conn.close()


@app.post("/api/ai/tasks/process-one", response_model=ActionResponse)
def ai_process_one_task(role: Role = Role.ADMIN) -> ActionResponse:
    if role not in {Role.SUPER_ADMIN, Role.ADMIN}:
        raise HTTPException(status_code=403, detail="no process permission")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_task_table(conn)
        init_ai_table(conn)
        task = pick_pending_task(conn)
        if not task:
            return ActionResponse(message="无待处理任务")
        s = get_settings(conn)
        risk_level, report_text, suggestion = analyze_photo_with_settings(
            task.file_path,
            task.phase,
            ai_mode=s.ai_mode,
            qwen_api_base=s.qwen_api_base,
            qwen_api_key=s.qwen_api_key,
            qwen_model=s.qwen_model,
        )
        save_ai_report(
            conn,
            photo_id=task.photo_id,
            risk_level=risk_level,
            report_text=report_text,
            suggestion=suggestion,
        )
        if risk_level in {"HIGH", "MEDIUM"}:
            init_alert_table(conn)
            create_alert(conn, level=risk_level, content=f"任务{task.id}分析风险：{risk_level}")
        mark_done(conn, task.id)
        _audit("AI_TASK_DONE", operator=role.value, target=f"task:{task.id}", detail=risk_level)
        return ActionResponse(message=f"任务{task.id}处理完成")
    finally:
        conn.close()


@app.get("/api/ai/tasks", response_model=list[AITaskRead])
def ai_task_list(limit: int = 100, role: Role = Role.ADMIN) -> list[AITaskRead]:
    if role not in {Role.SUPER_ADMIN, Role.ADMIN}:
        raise HTTPException(status_code=403, detail="no view permission")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_task_table(conn)
        rows = list_tasks(conn, limit=min(max(limit, 1), 500))
        return [AITaskRead(id=t.id, photo_id=t.photo_id, file_path=t.file_path, phase=t.phase, status=t.status, created_at=t.created_at) for t in rows]
    finally:
        conn.close()


@app.get("/api/alerts", response_model=list[AlertRead])
def get_alerts(unread_only: bool = False, limit: int = 100, role: Role = Role.ADMIN) -> list[AlertRead]:
    if role not in {Role.SUPER_ADMIN, Role.ADMIN}:
        raise HTTPException(status_code=403, detail="no view permission")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_alert_table(conn)
        rows = list_alerts(conn, unread_only=unread_only, limit=min(max(limit, 1), 500))
        return [AlertRead(id=a.id, level=a.level, content=a.content, is_read=a.is_read, created_at=a.created_at) for a in rows]
    finally:
        conn.close()


@app.post("/api/alerts/{alert_id}/read", response_model=ActionResponse)
def read_alert(alert_id: int, role: Role = Role.ADMIN) -> ActionResponse:
    if role not in {Role.SUPER_ADMIN, Role.ADMIN}:
        raise HTTPException(status_code=403, detail="no update permission")
    conn = sqlite3.connect(_sqlite_db_path())
    try:
        init_alert_table(conn)
        mark_read(conn, alert_id)
        return ActionResponse(message="告警已标记已读")
    finally:
        conn.close()
