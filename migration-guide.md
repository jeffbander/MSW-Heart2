# Flask to Node.js Migration Guide
# MSW CVI PTO Tracker System

## Pre-Migration Checklist

### 1. Data Backup
- [ ] Export complete PostgreSQL database dump
- [ ] Backup all static files and assets
- [ ] Save environment variables securely
- [ ] Document current system configurations
- [ ] Take screenshots of all UI screens

### 2. Dependency Analysis
- [ ] List all Python packages → Node.js equivalents
- [ ] Document all API integrations
- [ ] Map template functions to JavaScript
- [ ] Identify custom business logic modules

## Migration Steps

### Phase 1: Environment Setup (Day 1)

#### 1.1 Initialize Node.js Project
```bash
mkdir msw-cvi-pto-tracker
cd msw-cvi-pto-tracker
npm init -y
```

#### 1.2 Install Core Dependencies
```bash
# Core packages
npm install express typescript ts-node @types/node @types/express
npm install dotenv cors helmet compression morgan
npm install bcrypt jsonwebtoken cookie-parser
npm install express-validator express-rate-limit

# Database
npm install @prisma/client prisma
npm install pg

# Email
npm install nodemailer @types/nodemailer

# Development
npm install -D nodemon jest @types/jest supertest @types/supertest
npm install -D eslint prettier @typescript-eslint/eslint-plugin
```

#### 1.3 TypeScript Configuration
```json
// tsconfig.json
{
  "compilerOptions": {
    "target": "ES2020",
    "module": "commonjs",
    "lib": ["ES2020"],
    "outDir": "./dist",
    "rootDir": "./src",
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true,
    "resolveJsonModule": true,
    "declaration": true,
    "declarationMap": true,
    "sourceMap": true,
    "experimentalDecorators": true,
    "emitDecoratorMetadata": true
  },
  "include": ["src/**/*"],
  "exclude": ["node_modules", "dist", "tests"]
}
```

### Phase 2: Database Migration (Day 2-3)

#### 2.1 Initialize Prisma
```bash
npx prisma init
```

#### 2.2 Define Prisma Schema
```prisma
// prisma/schema.prisma
datasource db {
  provider = "postgresql"
  url      = env("DATABASE_URL")
}

generator client {
  provider = "prisma-client-js"
}

model User {
  id              String    @id @default(uuid())
  name            String
  email           String    @unique
  ptoBalanceHours Decimal   @default(60.0) @db.Decimal(5,2)
  ptoRefreshDate  DateTime  @default(dbgenerated("'2025-01-01'::date"))
  createdAt       DateTime  @default(now())
  updatedAt       DateTime  @updatedAt
  
  teamMember      TeamMember?
  manager         Manager?
}

model TeamMember {
  id          String       @id @default(uuid())
  userId      String       @unique
  team        Team
  position    String
  
  user        User         @relation(fields: [userId], references: [id], onDelete: Cascade)
  ptoRequests PTORequest[]
}

model Manager {
  id           String     @id @default(uuid())
  userId       String     @unique
  role         ManagerRole
  passwordHash String
  
  user         User       @relation(fields: [userId], references: [id], onDelete: Cascade)
}

model PTORequest {
  id                  String        @id @default(uuid())
  memberId            String
  startDate           DateTime      @db.Date
  endDate             DateTime      @db.Date
  ptoType             String
  status              RequestStatus @default(PENDING)
  managerTeam         String
  denialReason        String?
  isPartialDay        Boolean       @default(false)
  startTime           DateTime?     @db.Time
  endTime             DateTime?     @db.Time
  reason              String?
  timekeepingComplete YesNo         @default(No)
  coverageArranged    YesNo         @default(No)
  workflowComplete    YesNo         @default(No)
  createdAt           DateTime      @default(now())
  updatedAt           DateTime      @updatedAt
  submittedAt         DateTime      @default(now())
  
  member              TeamMember    @relation(fields: [memberId], references: [id], onDelete: Cascade)
  
  @@index([status, managerTeam])
  @@index([memberId, status])
  @@index([startDate, endDate])
}

enum Team {
  admin
  clinical
}

enum ManagerRole {
  admin
  clinical
  superadmin
  moa_supervisor
  echo_supervisor
}

enum RequestStatus {
  PENDING     @map("pending")
  IN_PROGRESS @map("in_progress")
  APPROVED    @map("approved")
  COMPLETED   @map("completed")
  DENIED      @map("denied")
}

enum YesNo {
  Yes
  No
}
```

#### 2.3 Data Migration Script
```typescript
// scripts/migrate-data.ts
import { PrismaClient } from '@prisma/client';
import { Client } from 'pg';

const prisma = new PrismaClient();
const oldDb = new Client({
  connectionString: process.env.OLD_DATABASE_URL
});

async function migrateData() {
  await oldDb.connect();
  
  // 1. Migrate Users
  const users = await oldDb.query('SELECT * FROM users');
  for (const user of users.rows) {
    await prisma.user.create({
      data: {
        id: user.id,
        name: user.name,
        email: user.email,
        ptoBalanceHours: user.pto_balance_hours,
        ptoRefreshDate: user.pto_refresh_date,
        createdAt: user.created_at
      }
    });
  }
  
  // 2. Migrate Team Members
  const members = await oldDb.query('SELECT * FROM team_members');
  for (const member of members.rows) {
    await prisma.teamMember.create({
      data: {
        id: member.id,
        userId: member.user_id,
        team: member.team,
        position: member.position
      }
    });
  }
  
  // 3. Migrate Managers
  const managers = await oldDb.query('SELECT * FROM managers');
  for (const manager of managers.rows) {
    await prisma.manager.create({
      data: {
        id: manager.id,
        userId: manager.user_id,
        role: manager.role,
        passwordHash: manager.password_hash
      }
    });
  }
  
  // 4. Migrate PTO Requests
  const requests = await oldDb.query('SELECT * FROM pto_requests');
  for (const request of requests.rows) {
    await prisma.pTORequest.create({
      data: {
        id: request.id,
        memberId: request.member_id,
        startDate: request.start_date,
        endDate: request.end_date,
        ptoType: request.pto_type,
        status: request.status.toUpperCase().replace(' ', '_'),
        managerTeam: request.manager_team,
        denialReason: request.denial_reason,
        isPartialDay: request.is_partial_day,
        startTime: request.start_time,
        endTime: request.end_time,
        reason: request.reason,
        timekeepingComplete: request.timekeeping_complete,
        coverageArranged: request.coverage_arranged,
        workflowComplete: request.workflow_complete,
        createdAt: request.created_at,
        updatedAt: request.updated_at,
        submittedAt: request.submitted_at
      }
    });
  }
  
  await oldDb.end();
  await prisma.$disconnect();
  console.log('Migration completed successfully!');
}

migrateData().catch(console.error);
```

### Phase 3: Backend Services (Day 4-7)

#### 3.1 Core Service Structure
```typescript
// src/services/PTOService.ts
import { PrismaClient } from '@prisma/client';
import { EmailService } from './EmailService';
import { BalanceService } from './BalanceService';

export class PTOService {
  constructor(
    private prisma: PrismaClient,
    private emailService: EmailService,
    private balanceService: BalanceService
  ) {}
  
  async submitRequest(data: PTORequestInput) {
    // 1. Create or find team member
    let member = await this.prisma.teamMember.findFirst({
      where: { user: { email: data.email } }
    });
    
    if (!member) {
      const user = await this.prisma.user.create({
        data: {
          name: data.name,
          email: data.email,
          teamMember: {
            create: {
              team: this.determineTeam(data.position),
              position: data.position
            }
          }
        },
        include: { teamMember: true }
      });
      member = user.teamMember!;
    }
    
    // 2. Create PTO request
    const request = await this.prisma.pTORequest.create({
      data: {
        memberId: member.id,
        startDate: new Date(data.startDate),
        endDate: new Date(data.endDate),
        ptoType: data.ptoType,
        managerTeam: this.determineManagerTeam(data.position),
        isPartialDay: data.isPartialDay || false,
        startTime: data.startTime ? new Date(`1970-01-01T${data.startTime}`) : null,
        endTime: data.endTime ? new Date(`1970-01-01T${data.endTime}`) : null,
        reason: data.reason
      },
      include: {
        member: { include: { user: true } }
      }
    });
    
    // 3. Send notification
    await this.emailService.sendSubmissionEmail(request);
    
    return request;
  }
  
  async approveRequest(requestId: string, managerId: string) {
    const request = await this.prisma.pTORequest.findUnique({
      where: { id: requestId },
      include: { member: { include: { user: true } } }
    });
    
    if (!request || request.status !== 'PENDING') {
      throw new Error('Invalid request state');
    }
    
    // Check balance
    const remainingHours = await this.balanceService.getRemainingHours(request.member.userId);
    const requestHours = this.calculateHours(request);
    const hasInsufficientPTO = remainingHours < requestHours;
    
    // Update to IN_PROGRESS and deduct balance immediately
    await this.prisma.$transaction([
      this.prisma.pTORequest.update({
        where: { id: requestId },
        data: { status: 'IN_PROGRESS' }
      }),
      this.prisma.user.update({
        where: { id: request.member.userId },
        data: {
          ptoBalanceHours: {
            decrement: requestHours
          }
        }
      })
    ]);
    
    // Send approval email
    await this.emailService.sendApprovalEmail(request);
    
    return {
      success: true,
      insufficientPTO: hasInsufficientPTO,
      newStatus: 'IN_PROGRESS'
    };
  }
  
  private determineTeam(position: string): 'admin' | 'clinical' {
    const clinicalPositions = [
      'APP', 'CVI RNs', 'Cardiac CT RNs', '4th Floor Echo RNs',
      'CVI MOAs', 'CVI Echo Techs', '4th Floor Echo Techs',
      'EKG Tech', 'Cardiac CT Techs', 'Nuclear Tech', 'Vascular Tech'
    ];
    
    const adminPositions = [
      'Front Desk/Admin', 'CT Desk', 'Echo Desk (4th Floor)', 'Authorization Team'
    ];
    
    if (clinicalPositions.includes(position)) return 'clinical';
    if (adminPositions.includes(position)) return 'admin';
    throw new Error(`Unknown position: ${position}`);
  }
  
  private determineManagerTeam(position: string): string {
    if (position === 'CVI MOAs') return 'moa_supervisor';
    if (['CVI Echo Techs', '4th Floor Echo Techs'].includes(position)) {
      return 'echo_supervisor';
    }
    return this.determineTeam(position);
  }
  
  private calculateHours(request: any): number {
    if (request.isPartialDay && request.startTime && request.endTime) {
      const start = request.startTime.getHours() * 60 + request.startTime.getMinutes();
      const end = request.endTime.getHours() * 60 + request.endTime.getMinutes();
      return (end - start) / 60;
    }
    
    const days = Math.ceil(
      (request.endDate.getTime() - request.startDate.getTime()) / (1000 * 60 * 60 * 24)
    ) + 1;
    return days * 7.5;
  }
}
```

### Phase 4: API Routes (Day 8-9)

#### 4.1 Express Server Setup
```typescript
// src/app.ts
import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import compression from 'compression';
import morgan from 'morgan';
import { authRouter } from './routes/auth.routes';
import { ptoRouter } from './routes/pto.routes';
import { employeeRouter } from './routes/employee.routes';
import { calendarRouter } from './routes/calendar.routes';
import { errorHandler } from './middleware/error.middleware';

const app = express();

// Security middleware
app.use(helmet());
app.use(cors());
app.use(compression());

// Logging
app.use(morgan('combined'));

// Body parsing
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Routes
app.use('/api/auth', authRouter);
app.use('/api/requests', ptoRouter);
app.use('/api/employees', employeeRouter);
app.use('/api/calendar', calendarRouter);

// Error handling
app.use(errorHandler);

export default app;
```

### Phase 5: Frontend Migration (Day 10-12)

#### 5.1 Template Conversion Strategy
- Convert Jinja2 templates to EJS or React components
- Migrate inline JavaScript to modules
- Update AJAX calls to use fetch API
- Implement real-time updates with WebSockets

#### 5.2 React Component Example
```tsx
// src/components/PTORequestForm.tsx
import React, { useState } from 'react';
import { submitPTORequest } from '../api/requests';

export const PTORequestForm: React.FC = () => {
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    position: '',
    startDate: '',
    endDate: '',
    ptoType: 'Vacation',
    isPartialDay: false,
    startTime: '',
    endTime: '',
    reason: ''
  });
  
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const response = await submitPTORequest(formData);
      alert('Request submitted successfully!');
    } catch (error) {
      alert('Error submitting request');
    }
  };
  
  return (
    <form onSubmit={handleSubmit}>
      {/* Form fields */}
    </form>
  );
};
```

### Phase 6: Testing Strategy (Day 13-14)

#### 6.1 Unit Tests
```typescript
// tests/services/PTOService.test.ts
describe('PTOService', () => {
  it('should deduct balance immediately on approval', async () => {
    const request = await ptoService.submitRequest(mockData);
    const initialBalance = 60;
    
    await ptoService.approveRequest(request.id, managerId);
    
    const user = await prisma.user.findUnique({
      where: { id: request.member.userId }
    });
    
    expect(user.ptoBalanceHours).toBeLessThan(initialBalance);
  });
  
  it('should enforce workflow dependencies', async () => {
    const request = await createInProgressRequest();
    
    const result = await ptoService.updateWorkflowStep(
      request.id,
      'complete',
      'Yes'
    );
    
    expect(result.error).toBe('Both TimeKeep and Coverage must be checked');
  });
});
```

### Phase 7: Deployment (Day 15)

#### 7.1 Google Cloud Deployment
```yaml
# app.yaml
runtime: nodejs16
env: standard
instance_class: F2

env_variables:
  NODE_ENV: "production"

automatic_scaling:
  min_instances: 1
  max_instances: 10
  target_cpu_utilization: 0.6

handlers:
- url: /.*
  script: auto
  secure: always
```

#### 7.2 Deployment Commands
```bash
# Build application
npm run build

# Run database migrations
npx prisma migrate deploy

# Deploy to Google Cloud
gcloud app deploy

# Set up Cloud SQL proxy
gcloud sql connect [INSTANCE_NAME] --user=postgres
```

## Post-Migration Checklist

### Data Validation
- [ ] All users migrated correctly
- [ ] PTO requests maintain status
- [ ] Balance calculations accurate
- [ ] Email notifications working
- [ ] Calendar events display correctly

### Functionality Testing
- [ ] Login/logout working
- [ ] Request submission
- [ ] Approval workflow
- [ ] Balance deduction
- [ ] Dashboard tabs
- [ ] Employee charts
- [ ] Calendar view

### Performance Testing
- [ ] Page load times < 2s
- [ ] API response times < 500ms
- [ ] Database query optimization
- [ ] Caching implementation

### Security Audit
- [ ] JWT tokens secure
- [ ] Password hashing verified
- [ ] SQL injection prevention
- [ ] XSS protection
- [ ] CORS configured

## Rollback Plan

### If Migration Fails
1. Keep old system running in parallel
2. DNS switch back to old system
3. Restore database from backup
4. Document issues for retry
5. Fix issues and reschedule

### Success Criteria
- Zero data loss
- All features functional
- Performance equal or better
- User acceptance completed
- 48 hours stable operation