from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PermitStatus(str, Enum):
    DRAFT = "DRAFT"
    IN_PROGRESS = "IN_PROGRESS"
    WAITING_REVIEW = "WAITING_REVIEW"
    REVIEWED = "REVIEWED"
    CLOSED = "CLOSED"
    ABNORMAL = "ABNORMAL"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class PermitCreate(BaseModel):
    team_id: int
    work_site: str
    risk_level: RiskLevel = RiskLevel.LOW
    permit_no: Optional[str] = Field(default=None, description="可后填")


class PermitNoUpdate(BaseModel):
    permit_no: str = Field(min_length=1, max_length=64)


class PermitRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    permit_no: Optional[str] = None
    team_id: int
    work_site: str
    risk_level: RiskLevel
    status: PermitStatus
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    closed_time: Optional[datetime] = None
    created_at: datetime


class ActionResponse(BaseModel):
    success: bool = True
    message: str


class SummaryResponse(BaseModel):
    total_permits: int
    closed_permits: int
    in_progress_permits: int
    abnormal_permits: int


class WebPermitRead(BaseModel):
    permit_no: Optional[str] = None
    team_id: int
    status: PermitStatus
    start_time: Optional[datetime] = None


class ExportResponse(BaseModel):
    success: bool = True
    message: str
    path: Optional[str] = None


class WebUserCreate(BaseModel):
    account: str
    password: str
    mobile: str
    name: str
    role: str
    team_id: Optional[int] = None


class WebUserRead(BaseModel):
    id: int
    account: str
    role: str
    team_id: Optional[int] = None
    status: str
    created_at: str


class WebUserRoleUpdate(BaseModel):
    role: str


class WebUserUpdate(BaseModel):
    role: str
    team_id: Optional[int] = None
    status: str = "ACTIVE"


class WebUserPasswordReset(BaseModel):
    new_password: str


class LoginRequest(BaseModel):
    account: str
    password: str


class LoginResponse(BaseModel):
    token: str
    role: str
    account: str


class PhotoUploadRequest(BaseModel):
    permit_id: int
    phase: str
    filename: str
    content_base64: str


class PhotoRead(BaseModel):
    id: int
    permit_id: int
    phase: str
    file_path: str
    created_at: str


class AIAnalyzeRequest(BaseModel):
    photo_id: int
    file_path: str
    phase: str


class AIReportRead(BaseModel):
    id: int
    photo_id: int
    risk_level: str
    report_text: str
    suggestion: str
    created_at: str


class SettingsRead(BaseModel):
    ai_mode: str
    qwen_api_base: str
    qwen_api_key: str
    qwen_model: str


class SettingsUpdate(BaseModel):
    ai_mode: str
    qwen_api_base: str = ""
    qwen_api_key: str = ""
    qwen_model: str = "qwen-vl-max"


class AITaskCreate(BaseModel):
    photo_id: int
    file_path: str
    phase: str


class AITaskRead(BaseModel):
    id: int
    photo_id: int
    file_path: str
    phase: str
    status: str
    created_at: str


class AlertRead(BaseModel):
    id: int
    level: str
    content: str
    is_read: int
    created_at: str
