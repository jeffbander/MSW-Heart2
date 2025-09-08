from sqlalchemy import Column, String, Numeric, DateTime, Boolean, Text, Time, Date, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from db import Base
import uuid
from datetime import date as date_class


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, nullable=False)
    pto_balance_hours = Column(Numeric(5, 2), default=60.0)
    pto_refresh_date = Column(Date, default=date_class(2025, 1, 1))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    team_member = relationship("TeamMember", back_populates="user", uselist=False)
    manager = relationship("Manager", back_populates="user", uselist=False)


class TeamMember(Base):
    __tablename__ = "team_members"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    team = Column(String(20), nullable=False)
    position = Column(String(50), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Constraints
    __table_args__ = (
        CheckConstraint("team IN ('admin', 'clinical')", name="check_team"),
    )

    # Relationships
    user = relationship("User", back_populates="team_member")
    pto_requests = relationship("PTORequest", back_populates="member")


class Manager(Base):
    __tablename__ = "managers"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    role = Column(String(30), nullable=False)
    password_hash = Column(String(256), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Constraints
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'clinical', 'superadmin', 'moa_supervisor', 'echo_supervisor')", name="check_role"),
    )

    # Relationships
    user = relationship("User", back_populates="manager")


class PTORequest(Base):
    __tablename__ = "pto_requests"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    member_id = Column(String, ForeignKey("team_members.id", ondelete="CASCADE"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    pto_type = Column(String(50), nullable=False)
    status = Column(String(20), default='pending', nullable=False)
    manager_team = Column(String(20), nullable=False)
    denial_reason = Column(Text)
    
    # Partial day support
    is_partial_day = Column(Boolean, default=False)
    start_time = Column(Time)
    end_time = Column(Time)
    reason = Column(Text)
    
    # Workflow tracking
    timekeeping_complete = Column(String(3), default='No')
    coverage_arranged = Column(String(3), default='No')
    workflow_complete = Column(String(3), default='No')
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())

    # Constraints
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'in_progress', 'approved', 'completed', 'denied')", name="check_status"),
        CheckConstraint("timekeeping_complete IN ('Yes', 'No')", name="check_timekeeping_complete"),
        CheckConstraint("coverage_arranged IN ('Yes', 'No')", name="check_coverage_arranged"),
        CheckConstraint("workflow_complete IN ('Yes', 'No')", name="check_workflow_complete"),
        CheckConstraint("end_date >= start_date", name="check_dates"),
        CheckConstraint(
            "(is_partial_day = 0) OR (is_partial_day = 1 AND start_time IS NOT NULL AND end_time IS NOT NULL)",
            name="check_partial_times"
        ),
    )

    # Relationships
    member = relationship("TeamMember", back_populates="pto_requests")