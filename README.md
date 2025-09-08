# MSW CVI PTO Tracker API - FastAPI Backend

A FastAPI-based backend application for the MSW CVI PTO (Paid Time Off) tracking system migration project.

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

4. **Run the application**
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

### Using the Mock Login

The application includes a mock authentication system for testing:

```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin.manager@mswcvi.com",
    "password": "admin123"
  }'
```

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

- **`app.py`** - Main FastAPI application with all endpoints
- **`models.py`** - Pydantic models for request/response validation
- **Mock Data** - In-memory storage for testing (replace with database)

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

## 🔧 Development Notes

### Current Limitations (Mock Implementation)

- **Authentication**: Uses mock JWT tokens (implement real JWT)
- **Database**: Uses in-memory dictionaries (implement PostgreSQL/Neon)
- **Email**: No email sending (implement SMTP notifications)  
- **Validation**: Basic validation (add comprehensive business rule validation)

### Next Steps for Production

1. **Database Integration**
   ```bash
   # Add database connection
   pip install asyncpg sqlalchemy alembic
   ```

2. **Real Authentication**  
   ```bash
   # Implement JWT with proper secrets
   pip install python-jose[cryptography] passlib[bcrypt]
   ```

3. **Email Notifications**
   ```bash
   # Add email service
   pip install aiosmtplib jinja2
   ```

4. **Environment Configuration**
   ```bash
   # Add environment variables
   pip install python-dotenv
   ```

### Environment Variables (Future)

Create a `.env` file with:
```env
DATABASE_URL=postgresql://user:password@localhost/pto_tracker
JWT_SECRET=your-secret-key
JWT_REFRESH_SECRET=your-refresh-secret
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email
SMTP_PASS=your-password
```

## 🧪 Testing

Run the test suite:
```bash
pytest
```

Or test individual endpoints:
```bash
pytest tests/test_auth.py -v
pytest tests/test_pto_requests.py -v
```

## 📦 Deployment

### Local Development
```bash
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

### Production
```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --workers 4
```

### Docker (Optional)
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 📚 Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Uvicorn Documentation](https://www.uvicorn.org/)
- [MSW CVI PTO Tracker Business Logic](./business-logic.md)
- [API Specification](./api-specification.yaml)

## ⚠️ Important Notes

This is a **starter implementation** for the MSW CVI PTO Tracker migration project. It includes:

✅ **Complete API structure** based on OpenAPI specification  
✅ **Business logic framework** with critical rule implementations  
✅ **Comprehensive data models** matching database schema  
✅ **Mock authentication** for immediate testing  

🚧 **Still needed for production**:
- Real database integration (PostgreSQL/Neon)
- Proper JWT authentication with secrets
- Email notification system
- Comprehensive test coverage
- Production deployment configuration

The codebase follows the exact business rules documented in the migration specifications and preserves all critical PTO workflow logic required for the medical practice system.