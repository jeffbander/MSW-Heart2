# System Architecture Documentation
# MSW CVI PTO Tracker - Node.js Migration

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                     Client Layer                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   Browser    │  │   Mobile     │  │   Calendar   │  │
│  │   (Web UI)   │  │   (Future)   │  │  Integration │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                  API Gateway Layer                       │
│  ┌──────────────────────────────────────────────────┐  │
│  │         Express.js + TypeScript Server           │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │  │
│  │  │   Auth   │  │   CORS   │  │   Rate       │  │  │
│  │  │   JWT    │  │  Headers │  │   Limiting   │  │  │
│  │  └──────────┘  └──────────┘  └──────────────┘  │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                  Business Logic Layer                    │
│  ┌──────────────────────────────────────────────────┐  │
│  │              Service Components                   │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │  │
│  │  │   PTO    │  │  Email   │  │   Balance    │  │  │
│  │  │  Service │  │  Service │  │   Service    │  │  │
│  │  └──────────┘  └──────────┘  └──────────────┘  │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │  │
│  │  │ Workflow │  │  Auth    │  │   Calendar   │  │  │
│  │  │  Engine  │  │  Service │  │   Service    │  │  │
│  │  └──────────┘  └──────────┘  └──────────────┘  │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                    Data Access Layer                     │
│  ┌──────────────────────────────────────────────────┐  │
│  │              Prisma ORM + TypeScript              │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │  │
│  │  │  Models  │  │ Migrations│  │   Query      │  │  │
│  │  │  & Types │  │  & Seeds  │  │   Builder    │  │  │
│  │  └──────────┘  └──────────┘  └──────────────┘  │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                   Database Layer                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │            PostgreSQL (Neon Database)             │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │  │
│  │  │  Tables  │  │  Indexes │  │   Triggers   │  │  │
│  │  │          │  │          │  │   & Views    │  │  │
│  │  └──────────┘  └──────────┘  └──────────────┘  │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

## Component Architecture

### 1. API Layer Components

#### Express Server Structure
```
src/
├── server.ts                 # Entry point
├── app.ts                   # Express app configuration
├── routes/
│   ├── auth.routes.ts       # Authentication endpoints
│   ├── pto.routes.ts        # PTO request endpoints
│   ├── employee.routes.ts   # Employee management
│   ├── calendar.routes.ts   # Calendar data endpoints
│   └── dashboard.routes.ts  # Dashboard view routes
├── middleware/
│   ├── auth.middleware.ts   # JWT validation
│   ├── rbac.middleware.ts   # Role-based access
│   ├── error.middleware.ts  # Error handling
│   └── validation.middleware.ts # Request validation
└── controllers/
    ├── auth.controller.ts
    ├── pto.controller.ts
    ├── employee.controller.ts
    └── dashboard.controller.ts
```

### 2. Business Logic Services

#### Service Layer Structure
```
src/services/
├── pto.service.ts           # PTO request logic
├── workflow.service.ts       # Workflow state machine
├── balance.service.ts        # Balance calculations
├── email.service.ts          # Email notifications
├── auth.service.ts           # Authentication logic
├── calendar.service.ts       # Calendar integration
└── employee.service.ts       # Employee management
```

#### PTO Service Core Methods
```typescript
class PTOService {
  // Request lifecycle
  async submitRequest(data: PTORequestInput): Promise<PTORequest>
  async approveRequest(id: string, managerId: string): Promise<ApprovalResult>
  async denyRequest(id: string, reason: string): Promise<void>
  
  // Workflow management
  async updateWorkflowStep(id: string, step: WorkflowStep): Promise<void>
  async completeWorkflow(id: string): Promise<void>
  
  // Status transitions
  async transitionStatus(id: string, newStatus: Status): Promise<void>
  async autoCompleteRequests(): Promise<number>
  
  // Queries
  async getRequestsByStatus(status: Status, team?: string): Promise<PTORequest[]>
  async getEmployeeRequests(employeeId: string): Promise<PTORequest[]>
}
```

### 3. Data Models

#### Entity Relationships
```
User (1) ──────── (1) TeamMember
  │                      │
  │                      │ (1)
  │                      ▼
  │                    (Many)
  └──── (1) Manager   PTORequests
```

#### Model Interfaces
```typescript
interface User {
  id: string;
  name: string;
  email: string;
  ptoBalanceHours: Decimal;
  ptoRefreshDate: Date;
  createdAt: Date;
}

interface TeamMember extends User {
  team: 'admin' | 'clinical';
  position: string;
  ptoRequests: PTORequest[];
}

interface Manager extends User {
  role: ManagerRole;
  passwordHash: string;
}

interface PTORequest {
  id: string;
  memberId: string;
  startDate: Date;
  endDate: Date;
  ptoType: PTOType;
  status: RequestStatus;
  managerTeam: string;
  // Workflow fields
  timekeepingComplete: boolean;
  coverageArranged: boolean;
  workflowComplete: boolean;
  // Timestamps
  createdAt: Date;
  updatedAt: Date;
}
```

### 4. State Management

#### Request State Machine
```typescript
enum RequestStatus {
  PENDING = 'pending',
  IN_PROGRESS = 'in_progress',
  APPROVED = 'approved',
  COMPLETED = 'completed',
  DENIED = 'denied'
}

class WorkflowStateMachine {
  private transitions = {
    [RequestStatus.PENDING]: [RequestStatus.IN_PROGRESS, RequestStatus.DENIED],
    [RequestStatus.IN_PROGRESS]: [RequestStatus.APPROVED],
    [RequestStatus.APPROVED]: [RequestStatus.COMPLETED],
    [RequestStatus.DENIED]: [],
    [RequestStatus.COMPLETED]: []
  };

  canTransition(from: RequestStatus, to: RequestStatus): boolean {
    return this.transitions[from].includes(to);
  }

  async transition(request: PTORequest, newStatus: RequestStatus): Promise<void> {
    if (!this.canTransition(request.status, newStatus)) {
      throw new Error(`Invalid transition from ${request.status} to ${newStatus}`);
    }
    
    // Apply side effects
    switch (newStatus) {
      case RequestStatus.IN_PROGRESS:
        await this.deductBalance(request);
        break;
      case RequestStatus.APPROVED:
        await this.validateWorkflowComplete(request);
        break;
      case RequestStatus.COMPLETED:
        await this.archiveRequest(request);
        break;
    }
    
    request.status = newStatus;
    await request.save();
  }
}
```

## Security Architecture

### 1. Authentication Flow
```
Client                  Server                  Database
  │                       │                        │
  ├──── POST /login ────> │                        │
  │     (email, pass)     │                        │
  │                       ├──── Verify User ────>  │
  │                       │<──── User Data ─────   │
  │                       │                        │
  │<──── JWT Token ────   │                        │
  │    (access+refresh)   │                        │
  │                       │                        │
  ├──── API Request ───>  │                        │
  │    (Bearer token)     │                        │
  │                       ├──── Validate JWT       │
  │                       ├──── Check Permissions  │
  │                       ├──── Execute Request -> │
  │<──── Response ─────   │<──── Data ──────────  │
```

### 2. Role-Based Access Control (RBAC)
```typescript
const permissions = {
  superadmin: ['*'],
  admin: [
    'pto:view:admin',
    'pto:approve:admin',
    'employee:manage:admin'
  ],
  clinical: [
    'pto:view:clinical',
    'pto:approve:clinical',
    'employee:manage:clinical'
  ],
  moa_supervisor: [
    'pto:view:moa',
    'pto:approve:moa'
  ],
  echo_supervisor: [
    'pto:view:echo',
    'pto:approve:echo'
  ]
};
```

### 3. Security Middleware Stack
```typescript
app.use(helmet());                    // Security headers
app.use(cors(corsOptions));          // CORS configuration
app.use(rateLimiter);                 // Rate limiting
app.use(express.json({ limit: '10mb' })); // Body parser with limit
app.use(mongoSanitize());             // NoSQL injection prevention
app.use(xss());                       // XSS protection
app.use(compression());               // Response compression
```

## Deployment Architecture

### 1. Google Cloud Platform Setup
```
┌──────────────────────────────────────────────┐
│            Google Cloud Platform              │
│                                               │
│  ┌─────────────────────────────────────────┐ │
│  │        Cloud Load Balancer              │ │
│  └─────────────────────────────────────────┘ │
│                     │                         │
│        ┌────────────┴────────────┐           │
│        ▼                         ▼           │
│  ┌───────────┐            ┌───────────┐     │
│  │  Cloud    │            │  Cloud    │     │
│  │  Run      │            │  Run      │     │
│  │ Instance 1│            │ Instance 2│     │
│  └───────────┘            └───────────┘     │
│        │                         │           │
│        └────────────┬────────────┘           │
│                     ▼                         │
│  ┌─────────────────────────────────────────┐ │
│  │     Cloud SQL (PostgreSQL/Neon)         │ │
│  └─────────────────────────────────────────┘ │
│                                               │
│  ┌─────────────────────────────────────────┐ │
│  │        Cloud Storage (Backups)          │ │
│  └─────────────────────────────────────────┘ │
└──────────────────────────────────────────────┘
```

### 2. Environment Configuration
```yaml
# Production
production:
  database:
    host: neon.database.url
    ssl: required
    pool_size: 20
  redis:
    host: redis.cloud.url
    ttl: 3600
  email:
    provider: sendgrid
    api_key: ${SENDGRID_API_KEY}

# Staging
staging:
  database:
    host: staging.neon.url
    ssl: preferred
    pool_size: 10
  redis:
    host: redis.staging.url
    ttl: 1800
    
# Development
development:
  database:
    host: localhost
    ssl: false
    pool_size: 5
  redis:
    host: localhost
    ttl: 300
```

## Performance Optimization

### 1. Database Optimization
```sql
-- Indexes for common queries
CREATE INDEX idx_pto_status_team ON pto_requests(status, manager_team);
CREATE INDEX idx_pto_member_status ON pto_requests(member_id, status);
CREATE INDEX idx_pto_dates ON pto_requests(start_date, end_date);
CREATE INDEX idx_user_email ON users(email);
CREATE INDEX idx_member_position ON team_members(position);

-- Materialized view for dashboard stats
CREATE MATERIALIZED VIEW dashboard_stats AS
SELECT 
  manager_team,
  status,
  COUNT(*) as count,
  DATE(created_at) as date
FROM pto_requests
GROUP BY manager_team, status, DATE(created_at);
```

### 2. Caching Strategy
```typescript
// Redis caching layers
const cacheKeys = {
  staffDirectory: 'staff:directory',           // TTL: 1 hour
  dashboardStats: 'dashboard:stats:{team}',    // TTL: 5 minutes
  employeeSummary: 'employee:{id}:summary',    // TTL: 15 minutes
  calendarEvents: 'calendar:events:{month}',   // TTL: 30 minutes
};

// Cache invalidation triggers
const invalidateOn = {
  submitRequest: ['dashboardStats', 'calendarEvents'],
  approveRequest: ['dashboardStats', 'employeeSummary', 'calendarEvents'],
  updateBalance: ['employeeSummary'],
  addEmployee: ['staffDirectory']
};
```

### 3. API Response Optimization
```typescript
// Pagination
interface PaginatedResponse<T> {
  data: T[];
  meta: {
    total: number;
    page: number;
    limit: number;
    hasMore: boolean;
  };
}

// Field selection
interface QueryOptions {
  select?: string[];
  include?: string[];
  limit?: number;
  offset?: number;
  orderBy?: string;
}

// Response compression
app.use(compression({
  filter: (req, res) => {
    if (req.headers['x-no-compression']) return false;
    return compression.filter(req, res);
  },
  level: 6
}));
```

## Monitoring & Logging

### 1. Logging Architecture
```typescript
// Structured logging with Winston
const logger = winston.createLogger({
  format: winston.format.json(),
  transports: [
    new winston.transports.File({ 
      filename: 'error.log', 
      level: 'error' 
    }),
    new winston.transports.File({ 
      filename: 'combined.log' 
    })
  ]
});

// Request logging middleware
app.use(morgan('combined', { 
  stream: { 
    write: message => logger.info(message) 
  } 
}));
```

### 2. Monitoring Metrics
```typescript
// Key metrics to track
const metrics = {
  // Business metrics
  requestsSubmitted: new Counter('pto_requests_submitted'),
  requestsApproved: new Counter('pto_requests_approved'),
  requestsDenied: new Counter('pto_requests_denied'),
  
  // Performance metrics
  apiLatency: new Histogram('api_request_duration_ms'),
  dbQueryTime: new Histogram('db_query_duration_ms'),
  cacheHitRate: new Gauge('cache_hit_rate'),
  
  // System metrics
  activeUsers: new Gauge('active_users_count'),
  errorRate: new Counter('error_rate'),
  memoryUsage: new Gauge('memory_usage_bytes')
};
```

## Migration Strategy

### Phase 1: Data Migration (Week 1)
1. Export Flask database to SQL dump
2. Transform schema for Prisma
3. Import data to Neon database
4. Validate data integrity

### Phase 2: API Development (Week 2-3)
1. Implement core services
2. Build API endpoints
3. Add authentication layer
4. Test with Postman/Jest

### Phase 3: Frontend Migration (Week 4)
1. Convert templates to EJS/React
2. Migrate JavaScript logic
3. Update API calls
4. Test UI functionality

### Phase 4: Testing & QA (Week 5)
1. Unit tests (>80% coverage)
2. Integration tests
3. Load testing
4. User acceptance testing

### Phase 5: Deployment (Week 6)
1. Setup GCP infrastructure
2. Deploy staging environment
3. Data migration dry run
4. Production deployment
5. Monitor and optimize

## Disaster Recovery

### Backup Strategy
- **Database**: Daily automated backups, 30-day retention
- **Code**: Git repository with tagged releases
- **Configurations**: Encrypted in Google Secret Manager
- **Recovery Time Objective (RTO)**: < 1 hour
- **Recovery Point Objective (RPO)**: < 24 hours

### Rollback Plan
1. Database snapshot before deployment
2. Blue-green deployment strategy
3. Feature flags for gradual rollout
4. Automated rollback on error threshold
5. Manual rollback procedure documented