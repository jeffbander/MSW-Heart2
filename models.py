from pydantic import BaseModel, EmailStr, validator, RootModel
from typing import Optional, List
from datetime import date, datetime, time
from enum import Enum
from decimal import Decimal
import uuid


class TeamEnum(str, Enum):
    ADMIN = "admin"
    CLINICAL = "clinical"


class ManagerRoleEnum(str, Enum):
    ADMIN = "admin"
    CLINICAL = "clinical"
    SUPERADMIN = "superadmin"
    MOA_SUPERVISOR = "moa_supervisor"
    ECHO_SUPERVISOR = "echo_supervisor"


class PTOTypeEnum(str, Enum):
    VACATION = "Vacation"
    SICK = "Sick"
    PERSONAL = "Personal"
    OTHER = "Other"


class StatusEnum(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    APPROVED = "approved"
    COMPLETED = "completed"
    DENIED = "denied"


class WorkflowEnum(str, Enum):
    YES = "Yes"
    NO = "No"


class WorkflowStepEnum(str, Enum):
    TIMEKEEPING = "timekeeping"
    COVERAGE = "coverage"
    COMPLETE = "complete"


# Base Models
class UserBase(BaseModel):
    name: str
    email: EmailStr
    pto_balance_hours: Optional[Decimal] = Decimal("60.0")
    pto_refresh_date: Optional[date] = date(2025, 1, 1)


class UserCreate(UserBase):
    pass


class User(UserBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Team Member Models
class TeamMemberBase(BaseModel):
    team: TeamEnum
    position: str


class TeamMemberCreate(TeamMemberBase):
    name: str
    email: EmailStr
    pto_balance_hours: Optional[Decimal] = Decimal("60.0")
    pto_refresh_date: Optional[date] = date(2025, 1, 1)


class TeamMember(TeamMemberBase):
    id: uuid.UUID
    user_id: uuid.UUID
    user: User
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Manager Models
class ManagerBase(BaseModel):
    role: ManagerRoleEnum


class ManagerCreate(ManagerBase):
    name: str
    email: EmailStr
    password: str
    pto_balance_hours: Optional[Decimal] = Decimal("60.0")
    pto_refresh_date: Optional[date] = date(2025, 1, 1)


class Manager(ManagerBase):
    id: uuid.UUID
    user_id: uuid.UUID
    user: User
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# PTO Request Models
class PTORequestBase(BaseModel):
    start_date: date
    end_date: date
    pto_type: PTOTypeEnum
    is_partial_day: Optional[bool] = False
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    reason: Optional[str] = None

    @validator('end_date')
    def validate_dates(cls, v, values):
        if 'start_date' in values and v < values['start_date']:
            raise ValueError('End date must be after start date')
        return v

    @validator('end_time')
    def validate_partial_day_times(cls, v, values):
        if values.get('is_partial_day'):
            if not values.get('start_time') or not v:
                raise ValueError('Start and end times required for partial day')
            if v <= values.get('start_time'):
                raise ValueError('End time must be after start time')
        return v


class PTORequestCreate(PTORequestBase):
    name: str
    email: EmailStr
    position: str


class PTORequestUpdate(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    pto_type: Optional[PTOTypeEnum] = None
    is_partial_day: Optional[bool] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    reason: Optional[str] = None


class PTORequest(PTORequestBase):
    id: uuid.UUID
    member_id: uuid.UUID
    status: StatusEnum = StatusEnum.PENDING
    manager_team: str
    denial_reason: Optional[str] = None
    timekeeping_complete: WorkflowEnum = WorkflowEnum.NO
    coverage_arranged: WorkflowEnum = WorkflowEnum.NO
    workflow_complete: WorkflowEnum = WorkflowEnum.NO
    created_at: datetime
    updated_at: Optional[datetime] = None
    submitted_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Request/Response Models
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    token: str
    refresh_token: str
    user: Manager


class RefreshRequest(BaseModel):
    refresh_token: str


class RefreshResponse(BaseModel):
    token: str
    refresh_token: str


class ApprovalResponse(BaseModel):
    success: bool
    insufficient_pto: Optional[bool] = False
    new_status: str
    request: PTORequest


class DenyRequest(BaseModel):
    reason: str


class WorkflowUpdateRequest(BaseModel):
    step: WorkflowStepEnum
    value: WorkflowEnum


class WorkflowUpdateResponse(BaseModel):
    success: bool
    new_status: Optional[str] = None
    error: Optional[str] = None


class BalanceUpdateRequest(BaseModel):
    balance_hours: Decimal
    refresh_date: Optional[date] = None


class DeleteEmployeeRequest(BaseModel):
    confirmation: str

    @validator('confirmation')
    def validate_confirmation(cls, v):
        if v != "DELETE":
            raise ValueError('Must type "DELETE" to confirm')
        return v


class PTOSummary(BaseModel):
    total_used_hours: Decimal
    total_used_days: Decimal
    remaining_hours: Decimal
    remaining_days: Decimal
    pending_requests: int
    refresh_date: date


class EmployeeSummaryResponse(BaseModel):
    employee: TeamMember
    pto_summary: PTOSummary
    requests: List[PTORequest]


class CalendarEvent(BaseModel):
    id: uuid.UUID
    title: str
    start: date
    end: date
    color: str
    extended_props: dict


class PaginatedResponse(BaseModel):
    data: List[PTORequest]
    meta: dict


class StaffMember(BaseModel):
    name: str
    email: EmailStr


class StaffDirectory(RootModel[dict]):
    pass


class ErrorResponse(BaseModel):
    error: str
    message: str
    status_code: int


# Position definitions for routing logic
CLINICAL_POSITIONS = [
    'APP', 'CVI RNs', 'Cardiac CT RNs', '4th Floor Echo RNs',
    'EKG Tech', 'Cardiac CT Techs', 'Nuclear Tech', 'Vascular Tech'
]

ADMIN_POSITIONS = [
    'Front Desk/Admin', 'CT Desk', 'Echo Desk (4th Floor)', 'Authorization Team'
]

MOA_POSITIONS = ['CVI MOAs']
ECHO_POSITIONS = ['CVI Echo Techs', '4th Floor Echo Techs']