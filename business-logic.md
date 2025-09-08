# Business Logic Documentation
# MSW CVI PTO Tracker System

## Core Business Rules

### 1. PTO Request Lifecycle Management

#### Status Transitions
```
PENDING → IN_PROGRESS → APPROVED → COMPLETE
    ↓
  DENIED
```

**Critical Logic:**
- **PENDING**: Initial state after submission
- **IN_PROGRESS**: Set immediately after manager approval, PTO balance deducted HERE
- **APPROVED**: Set after both workflow checkboxes complete
- **COMPLETE**: Auto-set when PTO end date passes
- **DENIED**: Terminal state with mandatory reason

#### Automatic State Transitions
```python
# Critical: Balance deduction happens at approval, not completion
def approve_request(request_id):
    # 1. Check current balance
    remaining_hours = member.get_remaining_pto_hours()
    
    # 2. Allow negative balance but flag warning
    has_insufficient_pto = remaining_hours < request_hours
    
    # 3. Move to IN_PROGRESS and deduct immediately
    request.status = 'in_progress'
    member.pto_balance_hours -= request_hours  # IMMEDIATE DEDUCTION
    
    # 4. Send approval email
    send_approval_email(request)
```

### 2. PTO Balance Calculation System

#### Balance Mathematics
- **Base Unit**: Hours (Decimal precision: 5,2)
- **Conversion**: 7.5 hours = 1 work day
- **Annual Allocation**: 60 hours (8 days)
- **Deduction Timing**: IMMEDIATE upon approval (not PTO date)

#### Critical Calculations
```python
# Hours to Days Conversion
days = round(hours / 7.5, 1)

# Partial Day Hours
if is_partial_day:
    hours = (end_time_minutes - start_time_minutes) / 60
else:
    hours = duration_days * 7.5

# Remaining Balance (already deducted from approved requests)
remaining = max(0, current_balance_hours)
```

#### Negative Balance Handling
- **Allowed**: System permits negative balances
- **Warning**: Flag shown but approval continues
- **Display**: Show negative values in red
- **Manager Override**: Can manually adjust balance

### 3. Position-Based Routing Logic

#### Routing Decision Tree
```python
def determine_manager_team(position):
    # Special supervisor overrides
    if position == 'CVI MOAs':
        return 'moa_supervisor'
    if position in ['CVI Echo Techs', '4th Floor Echo Techs']:
        return 'echo_supervisor'
    
    # Standard routing
    clinical_positions = [
        'APP', 'CVI RNs', 'Cardiac CT RNs', 
        '4th Floor Echo RNs', 'EKG Tech',
        'Cardiac CT Techs', 'Nuclear Tech', 'Vascular Tech'
    ]
    
    admin_positions = [
        'Front Desk/Admin', 'CT Desk', 
        'Echo Desk (4th Floor)', 'Authorization Team'
    ]
    
    if position in clinical_positions:
        return 'clinical'
    elif position in admin_positions:
        return 'admin'
    else:
        return team  # Fallback to team assignment
```

### 4. Workflow Step Requirements

#### Checkbox Dependencies
```javascript
// Both checkboxes MUST be checked before completion
function updateWorkflowStep(requestId, step, value) {
    if (step === 'complete') {
        // Enforce dependency
        if (!timekeeping_complete || !coverage_arranged) {
            return {
                success: false, 
                error: 'Both TimeKeep and Coverage must be checked'
            };
        }
        // Only then allow completion
        request.status = 'approved';
    }
}
```

#### Workflow State Machine
- **timekeeping_complete**: Binary (Yes/No)
- **coverage_arranged**: Binary (Yes/No)
- **workflow_complete**: Dependent on both above
- **Status Change**: Only when workflow_complete = Yes

### 5. Annual PTO Refresh Logic

#### Refresh Mechanism
```python
def check_and_refresh_pto_balances():
    today = date.today()
    
    # Find employees due for refresh
    employees = TeamMember.query.filter(
        TeamMember.pto_refresh_date <= today
    ).all()
    
    for employee in employees:
        # Reset to annual allocation
        employee.pto_balance_hours = 60.0
        
        # Set next refresh date (same day next year)
        next_year = date(
            today.year + 1, 
            employee.pto_refresh_date.month,
            employee.pto_refresh_date.day
        )
        employee.pto_refresh_date = next_year
```

### 6. Email Notification Triggers

#### Notification Decision Matrix
| Event | Recipient | Trigger Condition |
|-------|-----------|------------------|
| Submission | Manager | New request created |
| Approval | Employee | Status → in_progress |
| Denial | Employee | Status → denied |
| Completion | Employee | workflow_complete = Yes |

#### Email Routing Logic
```python
def find_notification_manager(request):
    # Hierarchy: Specific supervisor → Team manager → Superadmin
    if request.manager_team == 'clinical':
        if member.position == 'CVI MOAs':
            return get_manager('moa_supervisor')
        elif member.position in ['CVI Echo Techs', '4th Floor Echo Techs']:
            return get_manager('echo_supervisor')
        else:
            return get_manager('clinical')
    elif request.manager_team == 'admin':
        return get_manager('admin')
    else:
        return get_manager('superadmin')
```

### 7. Data Validation Rules

#### Request Validation
```python
# Date validation
if end_date < start_date:
    raise ValidationError("End date must be after start date")

# Partial day validation
if is_partial_day:
    if not (start_time and end_time):
        raise ValidationError("Times required for partial day")
    if end_time <= start_time:
        raise ValidationError("End time must be after start time")

# Email uniqueness
if TeamMember.query.filter_by(email=email).first():
    raise ValidationError("Employee already exists")

# Duplicate request check
existing = PTORequest.query.filter_by(
    member_id=member_id,
    start_date=start_date,
    end_date=end_date,
    status='pending'
).first()
if existing:
    raise ValidationError("Duplicate request exists")
```

### 8. Dashboard Tab Logic

#### Tab Data Filtering
```python
def get_tab_data(team, tab):
    if tab == 'pending':
        return PTORequest.query.filter_by(
            status='pending',
            manager_team=team
        ).all()
    
    elif tab == 'in_progress':
        return PTORequest.query.filter_by(
            status='in_progress',
            manager_team=team
        ).all()
    
    elif tab == 'approved':
        # Show completed workflow, awaiting PTO date
        return PTORequest.query.filter_by(
            status='approved',
            manager_team=team
        ).all()
    
    elif tab == 'total':
        # Only completed requests past end date
        completed = PTORequest.query.filter_by(
            status='completed',
            manager_team=team
        ).all()
        return [r for r in completed if r.end_date < today]
```

### 9. Employee Chart Calculations

#### PTO Summary Generation
```python
def get_employee_pto_summary(employee_id):
    # Get all approved/completed requests
    approved = PTORequest.query.filter_by(
        member_id=employee_id,
        status__in=['approved', 'in_progress', 'completed']
    ).all()
    
    # Calculate totals
    total_used_hours = sum(req.duration_hours for req in approved)
    total_used_days = round(total_used_hours / 7.5, 1)
    
    # Remaining (already deducted)
    remaining_hours = employee.pto_balance_hours
    remaining_days = round(remaining_hours / 7.5, 1)
    
    # Pending count
    pending = PTORequest.query.filter_by(
        member_id=employee_id,
        status='pending'
    ).count()
    
    return {
        'total_used_hours': total_used_hours,
        'total_used_days': total_used_days,
        'remaining_hours': remaining_hours,
        'remaining_days': remaining_days,
        'pending_requests': pending
    }
```

### 10. Calendar Display Rules

#### Event Rendering
```javascript
// Color mapping by PTO type
const colorMap = {
    'Vacation': '#007bff',  // Blue
    'Sick': '#fd7e14',      // Orange
    'Personal': '#28a745',  // Green
    'Other': '#6f42c1'      // Purple
};

// Only show approved/in_progress/completed
const displayStatuses = ['approved', 'in_progress', 'completed'];

// Event title format
title = `${employee_name} - ${pto_type}`;
```

### 11. Staff Directory Integration

#### Directory Merge Logic
```python
def get_complete_staff():
    # 1. Start with hardcoded base
    staff = HARDCODED_DIRECTORY.copy()
    
    # 2. Get database employees
    db_employees = TeamMember.query.all()
    
    # 3. Merge without duplicates (email as key)
    existing_emails = set(extract_emails(staff))
    
    for employee in db_employees:
        if employee.email not in existing_emails:
            add_to_directory(staff, employee)
    
    return staff
```

### 12. Delete Operations

#### Employee Deletion Cascade
```python
def delete_employee(email):
    # Confirmation required: User must type "DELETE"
    
    # 1. Find employee (check both tables)
    employee = TeamMember.query.filter_by(email=email).first()
    if not employee:
        employee = Manager.query.filter_by(email=email).first()
    
    # 2. Delete all PTO requests (cascade)
    PTORequest.query.filter_by(member_id=employee.id).delete()
    
    # 3. Delete employee record
    db.session.delete(employee)
    db.session.commit()
```

## Critical Business Constraints

### Must-Have Rules
1. **Balance deducted immediately on approval** (not PTO date)
2. **Both workflow checkboxes required** for completion
3. **Denial requires reason** (cannot be empty)
4. **Email as unique identifier** (no duplicates)
5. **Supervisor overrides** for MOA and Echo positions
6. **Negative balance allowed** with warning
7. **Auto-refresh on anniversary** date
8. **Status progression is linear** (no skipping)

### Data Integrity Rules
1. **No orphaned requests** (cascade delete)
2. **Timestamps on all state changes**
3. **Audit trail via updated_at**
4. **Email format validation**
5. **Date range validation**
6. **No hard deletes** (status-based soft delete)

### Performance Optimizations
1. **Database connection pooling** (300s recycle)
2. **Eager loading relationships**
3. **Indexed email columns**
4. **Cached staff directory**
5. **Batch status updates**
6. **AJAX for real-time updates**