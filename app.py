from fastapi import FastAPI, HTTPException, Depends, status, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import date, datetime
import uuid
from decimal import Decimal
from sqlalchemy.orm import Session
from passlib.context import CryptContext
import os
from dotenv import load_dotenv

# Database imports
from db import get_db
from sync_models import User as DBUser, TeamMember as DBTeamMember, Manager as DBManager, PTORequest as DBPTORequest

# Load environment variables
load_dotenv()

from models import (
    # Request/Response models
    LoginRequest, LoginResponse, RefreshRequest, RefreshResponse,
    PTORequestCreate, PTORequest, PTORequestUpdate, ApprovalResponse,
    DenyRequest, WorkflowUpdateRequest, WorkflowUpdateResponse,
    TeamMemberCreate, TeamMember, EmployeeSummaryResponse,
    BalanceUpdateRequest, DeleteEmployeeRequest, CalendarEvent,
    PaginatedResponse, StaffDirectory, ErrorResponse,
    
    # Enums
    StatusEnum, TeamEnum, ManagerRoleEnum, PTOTypeEnum,
    
    # Constants
    CLINICAL_POSITIONS, ADMIN_POSITIONS, MOA_POSITIONS, ECHO_POSITIONS
)

app = FastAPI(
    title="MSW CVI PTO Tracker API",
    version="2.0.0",
    description="RESTful API for PTO request management system"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# In-memory token storage (use Redis in production)
active_tokens = {}

# Helper functions
def determine_manager_team(position: str) -> str:
    """Determine manager team based on position routing rules."""
    if position in MOA_POSITIONS:
        return 'moa_supervisor'
    elif position in ECHO_POSITIONS:
        return 'echo_supervisor'
    elif position in CLINICAL_POSITIONS:
        return 'clinical'
    elif position in ADMIN_POSITIONS:
        return 'admin'
    else:
        # Fallback to team assignment logic would go here
        return 'admin'


def calculate_pto_hours(start_date: date, end_date: date, is_partial: bool = False,
                       start_time: str = None, end_time: str = None) -> Decimal:
    """Calculate PTO hours based on business rules."""
    if is_partial and start_time and end_time:
        # Parse times and calculate hours difference
        # Simplified calculation - in production parse actual times
        return Decimal("4.0")  # Mock partial day calculation
    else:
        # Full days: (end_date - start_date + 1) * 7.5
        days = (end_date - start_date).days + 1
        return Decimal(str(days * 7.5))


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    """Get current authenticated user from JWT token."""
    token = credentials.credentials
    if token not in active_tokens:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    manager_id = active_tokens[token]
    manager = db.query(DBManager).filter(DBManager.id == manager_id).first()
    if not manager:
        raise HTTPException(status_code=401, detail="User not found")
    
    return manager


# Authentication endpoints
@app.post("/api/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    """Manager login endpoint."""
    # Find manager by email
    manager = db.query(DBManager).join(DBUser).filter(DBUser.email == request.email).first()
    
    if not manager or not pwd_context.verify(request.password, manager.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Generate tokens
    token = "jwt_token_" + str(uuid.uuid4())
    refresh_token = "refresh_token_" + str(uuid.uuid4())
    
    # Store token mapping
    active_tokens[token] = manager.id
    
    # Prepare response data
    manager_data = {
        "id": manager.id,
        "user_id": manager.user_id,
        "role": manager.role,
        "user": {
            "id": manager.user.id,
            "name": manager.user.name,
            "email": manager.user.email,
            "pto_balance_hours": float(manager.user.pto_balance_hours),
            "pto_refresh_date": manager.user.pto_refresh_date.isoformat(),
            "created_at": manager.user.created_at.isoformat()
        },
        "created_at": manager.created_at.isoformat()
    }
    
    return LoginResponse(
        token=token,
        refresh_token=refresh_token,
        user=manager_data
    )


@app.post("/api/auth/logout")
async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Logout user."""
    token = credentials.credentials
    if token in active_tokens:
        del active_tokens[token]
    return {"message": "Logout successful"}


@app.post("/api/auth/refresh", response_model=RefreshResponse)
async def refresh_token(request: RefreshRequest):
    """Refresh JWT token."""
    # Mock refresh - implement actual JWT refresh logic
    new_token = "mock_jwt_token_" + str(uuid.uuid4())
    new_refresh_token = "mock_refresh_token_" + str(uuid.uuid4())
    
    return RefreshResponse(
        token=new_token,
        refresh_token=new_refresh_token
    )


# PTO Request endpoints
@app.get("/api/requests", response_model=PaginatedResponse)
async def get_requests(
    status: Optional[StatusEnum] = None,
    team: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user=Depends(get_current_user)
):
    """Get PTO requests filtered by role."""
    # Mock data - replace with actual database queries
    mock_requests = []
    
    return PaginatedResponse(
        data=mock_requests,
        meta={
            "total": 0,
            "page": page,
            "limit": limit,
            "has_more": False
        }
    )


@app.post("/api/requests", response_model=PTORequest, status_code=201)
async def submit_request(request: PTORequestCreate, db: Session = Depends(get_db)):
    """Submit new PTO request."""
    # Find or create team member
    member = db.query(DBTeamMember).join(DBUser).filter(DBUser.email == request.email).first()
    
    if not member:
        # Create new user and team member
        new_user = DBUser(
            name=request.name,
            email=request.email,
            pto_balance_hours=60.0
        )
        db.add(new_user)
        db.flush()  # Get the user ID
        
        # Determine team based on position
        team = 'clinical' if request.position in (CLINICAL_POSITIONS + MOA_POSITIONS + ECHO_POSITIONS) else 'admin'
        
        member = DBTeamMember(
            user_id=new_user.id,
            team=team,
            position=request.position
        )
        db.add(member)
        db.flush()  # Get the member ID
    
    # Determine manager team based on position
    manager_team = determine_manager_team(request.position)
    
    # Create new PTO request
    db_request = DBPTORequest(
        member_id=member.id,
        start_date=request.start_date,
        end_date=request.end_date,
        pto_type=request.pto_type.value,
        status='pending',
        manager_team=manager_team,
        is_partial_day=request.is_partial_day or False,
        start_time=request.start_time,
        end_time=request.end_time,
        reason=request.reason,
        timekeeping_complete='No',
        coverage_arranged='No',
        workflow_complete='No'
    )
    
    db.add(db_request)
    db.commit()
    db.refresh(db_request)
    
    # TODO: Send email notification to manager
    
    # Convert to response format
    return PTORequest(
        id=db_request.id,
        member_id=db_request.member_id,
        start_date=db_request.start_date,
        end_date=db_request.end_date,
        pto_type=request.pto_type,
        status=StatusEnum(db_request.status),
        manager_team=db_request.manager_team,
        is_partial_day=db_request.is_partial_day,
        start_time=db_request.start_time,
        end_time=db_request.end_time,
        reason=db_request.reason,
        timekeeping_complete=WorkflowEnum(db_request.timekeeping_complete),
        coverage_arranged=WorkflowEnum(db_request.coverage_arranged),
        workflow_complete=WorkflowEnum(db_request.workflow_complete),
        created_at=db_request.created_at,
        submitted_at=db_request.submitted_at
    )


@app.get("/api/requests/{request_id}", response_model=PTORequest)
async def get_request(request_id: uuid.UUID, current_user=Depends(get_current_user)):
    """Get single PTO request."""
    if str(request_id) not in mock_pto_requests:
        raise HTTPException(status_code=404, detail="Request not found")
    
    return mock_pto_requests[str(request_id)]


@app.put("/api/requests/{request_id}", response_model=PTORequest)
async def update_request(
    request_id: uuid.UUID, 
    update_data: PTORequestUpdate,
    current_user=Depends(get_current_user)
):
    """Update PTO request."""
    if str(request_id) not in mock_pto_requests:
        raise HTTPException(status_code=404, detail="Request not found")
    
    request = mock_pto_requests[str(request_id)]
    
    # Update fields if provided
    update_dict = update_data.dict(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(request, field, value)
    
    return request


@app.delete("/api/requests/{request_id}", status_code=204)
async def delete_request(request_id: uuid.UUID, current_user=Depends(get_current_user)):
    """Delete PTO request."""
    if str(request_id) not in mock_pto_requests:
        raise HTTPException(status_code=404, detail="Request not found")
    
    del mock_pto_requests[str(request_id)]


@app.put("/api/requests/{request_id}/approve", response_model=ApprovalResponse)
async def approve_request(request_id: uuid.UUID, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    """Approve PTO request - Critical: Balance deducted immediately."""
    # Find the PTO request
    db_request = db.query(DBPTORequest).filter(DBPTORequest.id == str(request_id)).first()
    if not db_request:
        raise HTTPException(status_code=404, detail="Request not found")
    
    # Get the team member and user
    member = db.query(DBTeamMember).filter(DBTeamMember.id == db_request.member_id).first()
    user = db.query(DBUser).filter(DBUser.id == member.user_id).first()
    
    # Calculate hours needed
    duration_hours = calculate_pto_hours(
        db_request.start_date, 
        db_request.end_date,
        db_request.is_partial_day,
        str(db_request.start_time) if db_request.start_time else None,
        str(db_request.end_time) if db_request.end_time else None
    )
    
    # Check current balance and flag if insufficient
    current_balance = user.pto_balance_hours
    insufficient_pto = current_balance < duration_hours
    
    # Critical: Move to IN_PROGRESS and deduct balance immediately
    db_request.status = 'in_progress'
    user.pto_balance_hours = current_balance - duration_hours  # IMMEDIATE DEDUCTION
    
    db.commit()
    db.refresh(db_request)
    
    # TODO: Send approval email
    
    # Convert to response format
    response_request = PTORequest(
        id=db_request.id,
        member_id=db_request.member_id,
        start_date=db_request.start_date,
        end_date=db_request.end_date,
        pto_type=PTOTypeEnum(db_request.pto_type),
        status=StatusEnum(db_request.status),
        manager_team=db_request.manager_team,
        is_partial_day=db_request.is_partial_day,
        start_time=db_request.start_time,
        end_time=db_request.end_time,
        reason=db_request.reason,
        timekeeping_complete=WorkflowEnum(db_request.timekeeping_complete),
        coverage_arranged=WorkflowEnum(db_request.coverage_arranged),
        workflow_complete=WorkflowEnum(db_request.workflow_complete),
        created_at=db_request.created_at,
        submitted_at=db_request.submitted_at
    )
    
    return ApprovalResponse(
        success=True,
        insufficient_pto=insufficient_pto,
        new_status=db_request.status,
        request=response_request
    )


@app.put("/api/requests/{request_id}/deny", response_model=PTORequest)
async def deny_request(
    request_id: uuid.UUID, 
    deny_data: DenyRequest,
    current_user=Depends(get_current_user)
):
    """Deny PTO request."""
    if str(request_id) not in mock_pto_requests:
        raise HTTPException(status_code=404, detail="Request not found")
    
    request = mock_pto_requests[str(request_id)]
    request.status = StatusEnum.DENIED
    request.denial_reason = deny_data.reason
    
    # TODO: Send denial email
    
    return request


@app.put("/api/requests/{request_id}/workflow", response_model=WorkflowUpdateResponse)
async def update_workflow(
    request_id: uuid.UUID,
    workflow_data: WorkflowUpdateRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update workflow step - Critical: Both checkboxes required for completion."""
    # Find the PTO request
    db_request = db.query(DBPTORequest).filter(DBPTORequest.id == str(request_id)).first()
    if not db_request:
        raise HTTPException(status_code=404, detail="Request not found")
    
    # Update the specific workflow step
    if workflow_data.step.value == "timekeeping":
        db_request.timekeeping_complete = workflow_data.value.value
    elif workflow_data.step.value == "coverage":
        db_request.coverage_arranged = workflow_data.value.value
    elif workflow_data.step.value == "complete":
        # Critical: Both checkboxes must be checked before completion
        if (db_request.timekeeping_complete != "Yes" or 
            db_request.coverage_arranged != "Yes"):
            return WorkflowUpdateResponse(
                success=False,
                error="Both TimeKeep and Coverage must be checked"
            )
        # Move to approved status
        db_request.status = 'approved'
        db_request.workflow_complete = workflow_data.value.value
        
        db.commit()
        
        return WorkflowUpdateResponse(
            success=True,
            new_status=db_request.status
        )
    
    db.commit()
    return WorkflowUpdateResponse(success=True)


# Employee Management endpoints
@app.get("/api/employees", response_model=List[TeamMember])
async def get_employees(
    team: Optional[TeamEnum] = None,
    position: Optional[str] = None,
    current_user=Depends(get_current_user)
):
    """List all employees."""
    # Mock data - replace with actual database query
    return []


@app.post("/api/employees", response_model=TeamMember, status_code=201)
async def add_employee(employee_data: TeamMemberCreate, current_user=Depends(get_current_user)):
    """Add new employee."""
    # TODO: Check for duplicate email
    # TODO: Create user and team member records
    
    new_employee = TeamMember(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        team=employee_data.team,
        position=employee_data.position,
        user={
            "id": str(uuid.uuid4()),
            "name": employee_data.name,
            "email": employee_data.email,
            "pto_balance_hours": employee_data.pto_balance_hours,
            "pto_refresh_date": employee_data.pto_refresh_date,
            "created_at": datetime.now()
        },
        created_at=datetime.now()
    )
    
    return new_employee


@app.get("/api/employees/{email}", response_model=TeamMember)
async def get_employee(email: str, current_user=Depends(get_current_user)):
    """Get employee details."""
    # Mock implementation
    raise HTTPException(status_code=404, detail="Employee not found")


@app.delete("/api/employees/{email}", status_code=204)
async def delete_employee(
    email: str, 
    confirm_data: DeleteEmployeeRequest,
    current_user=Depends(get_current_user)
):
    """Delete employee with confirmation."""
    # Confirmation validation handled by model
    # TODO: Delete employee and cascade PTO requests
    pass


@app.get("/api/employees/{email}/summary", response_model=EmployeeSummaryResponse)
async def get_employee_summary(email: str, current_user=Depends(get_current_user)):
    """Get employee PTO summary."""
    # Mock implementation
    raise HTTPException(status_code=404, detail="Employee not found")


@app.put("/api/employees/{email}/balance", response_model=TeamMember)
async def update_employee_balance(
    email: str,
    balance_data: BalanceUpdateRequest,
    current_user=Depends(get_current_user)
):
    """Update employee PTO balance."""
    # Mock implementation
    raise HTTPException(status_code=404, detail="Employee not found")


# Calendar endpoints
@app.get("/api/calendar", response_model=List[CalendarEvent])
async def get_calendar_events(
    start: date = Query(...),
    end: date = Query(...),
    team: Optional[str] = None,
    current_user=Depends(get_current_user)
):
    """Get calendar events for approved PTO."""
    # Mock calendar events
    return []


# Staff directory endpoint
@app.get("/api/staff-directory", response_model=StaffDirectory)
async def get_staff_directory(db: Session = Depends(get_db)):
    """Get staff directory (public endpoint)."""
    # Get all team members from database
    members = db.query(DBTeamMember).join(DBUser).all()
    
    # Organize by team and position
    directory = {}
    
    for member in members:
        team = member.team
        position = member.position
        
        if team not in directory:
            directory[team] = {}
        
        if position not in directory[team]:
            directory[team][position] = []
        
        directory[team][position].append({
            "name": member.user.name,
            "email": member.user.email
        })
    
    return directory


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now()}


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Global HTTP exception handler."""
    return ErrorResponse(
        error=exc.detail,
        message=str(exc.detail),
        status_code=exc.status_code
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)