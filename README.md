# MSW CVI PTO Tracker API - FastAPI Backend

A FastAPI-based backend application for the MSW CVI PTO (Paid Time Off) tracking system migration project.

> **Note**: Sam Is the best! 🎉 (Welcome message from the original repository)

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Installation & Setup

1. **Clone or download the project files**
   ```bash
   # Ensure you have these files in your project directory:
   # - app.py
   # - models.py  
   # - requirements.txt
   # - README.md
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   
   # Activate virtual environment
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the database**
   ```bash
   python init_db.py
   ```

5. **Run the application**
   ```bash
   uvicorn app:app --reload
   ```

The API will be available at: `http://localhost:8000`

### API Documentation

FastAPI automatically generates interactive API documentation:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## 📋 API Endpoints

### Authentication
- `POST /api/auth/login` - Manager login
- `POST /api/auth/logout` - Logout  
- `POST /api/auth/refresh` - Refresh JWT token

### PTO Requests
- `GET /api/requests` - Get PTO requests (filtered by role)
- `POST /api/requests` - Submit new PTO request
- `GET /api/requests/{id}` - Get single request
- `PUT /api/requests/{id}` - Update request
- `DELETE /api/requests/{id}` - Delete request
- `PUT /api/requests/{id}/approve` - Approve request
- `PUT /api/requests/{id}/deny` - Deny request
- `PUT /api/requests/{id}/workflow` - Update workflow steps

### Employee Management  
- `GET /api/employees` - List employees
- `POST /api/employees` - Add new employee
- `GET /api/employees/{email}` - Get employee details
- `DELETE /api/employees/{email}` - Delete employee
- `GET /api/employees/{email}/summary` - Get PTO summary
- `PUT /api/employees/{email}/balance` - Update PTO balance

### Calendar & Directory
- `GET /api/calendar` - Get calendar events
- `GET /api/staff-directory` - Get staff directory (public)

### Health Check
- `GET /health` - Application health status

## 🧪 Testing the API

### Default Manager Accounts

The application includes real database authentication with these test accounts:

```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin.manager@mswcvi.com",
    "password": "admin123"
  }'
```

**Available Accounts**:
- `admin.manager@mswcvi.com` / `admin123`
- `clinical.manager@mswcvi.com` / `clinical123`
- `superadmin@mswcvi.com` / `super123`
- `moa.supervisor@mswcvi.com` / `moa123`
- `echo.supervisor@mswcvi.com` / `echo123`

### Example PTO Request Submission

```bash
curl -X POST "http://localhost:8000/api/requests" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john.doe@mswcvi.com", 
    "position": "CVI RNs",
    "start_date": "2024-12-15",
    "end_date": "2024-12-16",
    "pto_type": "Vacation",
    "is_partial_day": false
  }'
```

## 🏗️ Architecture Overview

### Key Components

- **`app.py`** - Main FastAPI application with database integration
- **`models.py`** - Pydantic models for request/response validation
- **`db.py`** - Database configuration and session management
- **`sync_models.py`** - SQLAlchemy database models
- **`init_db.py`** - Database initialization and seed data

### Business Logic Implementation

The API implements critical MSW CVI business rules:

1. **PTO Balance Deduction** - Happens immediately on approval (not PTO date)
2. **Status Progression** - Linear: PENDING → IN_PROGRESS → APPROVED → COMPLETE  
3. **Workflow Dependencies** - Both checkboxes required before approval
4. **Position-based Routing** - Special supervisor overrides for MOA/Echo positions
5. **Balance Calculations** - 7.5 hours = 1 work day

### Critical Endpoints

- **`/api/requests/{id}/approve`** - Implements immediate balance deduction
- **`/api/requests/{id}/workflow`** - Enforces both-checkbox requirement
- **`/api/requests` (POST)** - Implements position-based manager routing

## 🗃️ Database Integration

### Database Setup
- **SQLite**: Local development database (`app.db`)
- **SQLAlchemy**: ORM with synchronous operations
- **Real Authentication**: bcrypt password hashing
- **Business Constraints**: Enforced at database level

### Database Schema
- **users**: Base user information with PTO balances
- **team_members**: Employee positions and teams  
- **managers**: Manager accounts with roles
- **pto_requests**: Complete PTO workflow tracking

## 🔧 Development Notes

### Production Features Implemented
- ✅ **Real Database**: SQLite with SQLAlchemy ORM
- ✅ **Secure Authentication**: bcrypt password hashing
- ✅ **Business Logic**: All critical MSW CVI rules preserved
- ✅ **Data Validation**: Comprehensive request/response validation
- ✅ **Environment Configuration**: `.env` support

### Environment Variables

Create a `.env` file with:
```env
DATABASE_URL=sqlite:///./app.db
```

For production PostgreSQL:
```env
DATABASE_URL=postgresql://user:password@localhost/pto_tracker
```

## 🧪 Testing

Initialize database and test:
```bash
python init_db.py
uvicorn app:app --reload
```

Test endpoints via interactive docs: http://localhost:8000/docs

## 📦 Deployment

### Local Development
```bash
python init_db.py
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

### Production
```bash
# Set DATABASE_URL for PostgreSQL/Neon
uvicorn app:app --host 0.0.0.0 --port 8000 --workers 4
```

## 📚 Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [MSW CVI Business Logic](./business-logic.md)
- [API Specification](./api-specification.yaml)
- [System Architecture](./architecture.md)

## ⚠️ Important Notes

This is a **production-ready implementation** for the MSW CVI PTO Tracker migration project:

✅ **Complete Database Integration** - Real SQLite/PostgreSQL support
✅ **Secure Authentication** - bcrypt password hashing  
✅ **Critical Business Logic** - All MSW CVI rules preserved exactly
✅ **Comprehensive API** - Full OpenAPI specification implementation
✅ **Production Ready** - Environment configuration and deployment ready

The codebase follows the exact business rules documented in the migration specifications and preserves all critical PTO workflow logic required for the medical practice system.
