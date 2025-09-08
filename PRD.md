# Product Requirements Document (PRD)
# MSW CVI PTO Tracker System

## Product Overview
A comprehensive web-based Paid Time Off (PTO) tracking system designed specifically for the MSW CVI medical practice. The application manages the complete lifecycle of PTO requests from submission through approval, timekeeping, and completion.

## Target Users
- **Team Members**: Clinical and administrative staff submitting PTO requests
- **Managers**: Department managers approving/denying requests
  - Admin Manager
  - Clinical Manager
  - MOA Supervisor
  - Echo Supervisor
  - Super Admin

## Core Features

### 1. PTO Request Submission
- **Employee Information Capture**
  - Name (required)
  - Email (required, unique identifier)
  - Position (dropdown selection)
  - Team (auto-determined by position)
  
- **Request Types**
  - Full day requests (multiple days)
  - Partial day requests (hourly)
  - PTO types: Vacation, Sick, Personal, Other
  
- **Request Details**
  - Start date/end date for full days
  - Single date with start/end times for partial days
  - Optional reason field (required for partial days)
  - Automatic duration calculation (hours and days)

### 2. Role-Based Access Control

#### Manager Roles
- **Super Admin**: Full system access, all teams
- **Admin Manager**: Admin team requests only
- **Clinical Manager**: Clinical team requests only
- **MOA Supervisor**: CVI MOAs requests only
- **Echo Supervisor**: Echo Tech requests only

#### Position-Based Routing
- **Clinical Positions** → Clinical Manager
  - APP, CVI RNs, Cardiac CT RNs, 4th Floor Echo RNs
  - CVI MOAs → MOA Supervisor (override)
  - CVI Echo Techs, 4th Floor Echo Techs → Echo Supervisor (override)
  - EKG Tech, Cardiac CT Techs, Nuclear Tech, Vascular Tech
  
- **Admin Positions** → Admin Manager
  - Front Desk/Admin, CT Desk, Echo Desk (4th Floor), Authorization Team

### 3. PTO Workflow Lifecycle

#### Status Progression
1. **Pending** (Initial submission)
2. **In Progress** (Approved by manager, PTO balance deducted)
3. **Approved** (All workflow steps complete, awaiting PTO date)
4. **Complete** (PTO date has passed)
5. **Denied** (Request rejected with reason)

#### Workflow Steps (In Progress Status)
- **TimeKeep Complete**: Added to timekeeping system
- **Coverage Arranged**: Coverage confirmed for absence
- **Mark Complete**: Only available when both checkboxes marked

### 4. PTO Balance Management

#### Balance System
- **Initial Balance**: 60 hours (8 days) annually
- **Conversion Rate**: 7.5 hours = 1 work day
- **Immediate Deduction**: Balance deducted upon approval (not PTO date)
- **Negative Balance**: Allowed with warning flag
- **Annual Refresh**: Automatic on employee's refresh date

#### Balance Operations
- View remaining balance (days and hours)
- Manager can manually adjust balance
- Manager can update refresh date
- Automatic refresh on anniversary date

### 5. Dashboard Features

#### Tabs Organization
- **Pending**: New requests awaiting approval
- **In Progress**: Approved requests needing workflow completion
- **Approved**: Completed workflow, awaiting PTO date
- **Total**: Historical completed requests

#### Dashboard Capabilities
- Real-time request counts per tab
- Quick approve/deny with modal dialogs
- Workflow checkbox management
- Employee PTO charts with full history
- Search and filter functionality
- Add/delete team members

### 6. Employee Management

#### Employee Data
- Name, email, position, team
- PTO balance (hours/days)
- Refresh date
- Request history

#### Employee Operations
- View comprehensive PTO chart
- Add manual PTO entries
- Edit existing requests
- Delete PTO entries
- Update balance and refresh date
- Delete employee (with confirmation)

### 7. Calendar Integration

#### Calendar Features
- Visual display of approved PTO
- Color-coded by PTO type
- Hover details with employee info
- Auto-refresh on status changes
- FullCalendar.js integration

#### Calendar Color Scheme
- Vacation: Blue (#007bff)
- Sick: Orange (#fd7e14)
- Personal: Green (#28a745)
- Other: Purple (#6f42c1)

### 8. Email Notifications

#### Notification Types
- **Submission**: Manager notified of new request
- **Approval**: Employee notified of approval
- **Denial**: Employee notified with reason
- **Completion**: Employee notified when workflow complete

#### Email Configuration
- SMTP integration (Gmail default)
- Fallback to console logging
- Environment variable configuration
- HTML email templates

### 9. Staff Directory

#### Directory Structure
- Hardcoded base directory (comprehensive staff list)
- Dynamic database additions
- Team/position organization
- Email as unique identifier

#### Directory Integration
- Dropdown population in forms
- Auto-complete functionality
- Position-based team assignment
- Manager routing logic

### 10. Data Validation & Error Handling

#### Validation Rules
- Email format validation
- Date range validation (end >= start)
- Partial day time validation
- PTO balance warnings
- Duplicate request prevention

#### Error Handling
- User-friendly error messages
- Form validation feedback
- API error responses
- Database constraint handling

## Technical Requirements

### Performance
- Page load < 2 seconds
- Real-time updates without refresh
- Concurrent user support
- Database connection pooling

### Security
- Password hashing (Werkzeug)
- Session-based authentication
- Role-based authorization
- CSRF protection
- SQL injection prevention

### Compatibility
- Modern browsers (Chrome, Firefox, Safari, Edge)
- Mobile responsive design
- Bootstrap 5 framework
- Dark theme support

### Integration
- PostgreSQL/SQLite database
- SMTP email service
- FullCalendar.js
- Font Awesome icons
- Bootstrap modals

## Business Rules

### PTO Calculation
- 7.5 hours = 1 work day
- Partial days calculated by hours
- Duration includes start and end dates
- Balance deducted immediately on approval

### Approval Rules
- Only designated manager can approve
- Super admin can approve all
- Cannot approve own requests
- Denial requires reason

### Workflow Rules
- Both checkboxes required for completion
- Status progression is linear
- Cannot skip workflow steps
- Automatic status updates

### Data Retention
- All requests retained indefinitely
- Audit trail via timestamps
- No hard deletes (status-based)
- Historical reporting capability

## Success Metrics
- Request processing time < 24 hours
- Zero lost PTO requests
- 100% email delivery rate
- < 1% system downtime
- User satisfaction > 90%

## Future Enhancements
- Mobile app development
- Integration with HR systems
- Advanced reporting/analytics
- Bulk request processing
- Holiday calendar integration
- Team coverage visualization
- Automated approval rules
- PTO accrual calculations