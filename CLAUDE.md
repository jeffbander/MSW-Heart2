# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a documentation repository for the MSW CVI PTO Tracker system migration project. The repository contains comprehensive documentation for migrating a Flask/Python PTO tracking system to Node.js/TypeScript for Mount Sinai's MSW CVI medical practice.

## Repository Structure

This documentation-only repository contains the following key files:

- **PRD.md** - Product Requirements Document with detailed feature specifications
- **architecture.md** - System architecture and component design for the Node.js migration
- **business-logic.md** - Critical business rules that must be preserved during migration
- **api-specification.yaml** - OpenAPI specification for the REST API endpoints
- **migration-guide.md** - Step-by-step migration strategy and deployment plan
- **database-schema.sql** - Database schema definitions and migration scripts

## Core Business Context

**⚠️ CRITICAL**: This is a MIGRATION project for a production medical practice system. ALL existing business logic must be preserved exactly. The documentation serves as the definitive specification for:

### Key Business Rules (MUST PRESERVE)
1. **PTO Balance Deduction** - Happens immediately on approval, NOT on PTO date
2. **Status Progression** - Linear: PENDING → IN_PROGRESS → APPROVED → COMPLETE
3. **Workflow Dependencies** - Both checkboxes (timekeeping + coverage) required before approval
4. **Position-based Routing** - Special supervisor overrides for MOA and Echo Tech positions
5. **Balance Calculations** - 7.5 hours = 1 work day exactly
6. **Negative Balances** - Allowed with warning flags

### Technology Migration Path
- **From**: Flask/Python + SQLAlchemy + Jinja2 templates
- **To**: Node.js/TypeScript + Express + Prisma ORM + EJS/React

## Documentation Standards

When working with these files:

### Content Guidelines
- Preserve all technical accuracy - this is production system documentation
- Maintain consistency across all documentation files
- Keep API specifications synchronized with business logic
- Update migration checklists when requirements change

### File Relationships
- Changes to `business-logic.md` should be reflected in `api-specification.yaml`
- Updates to `architecture.md` may require corresponding `migration-guide.md` updates
- Database schema changes affect multiple files simultaneously

### Validation Commands
Since this is a documentation repository, validation involves:
```bash
# Check YAML syntax
yamllint api-specification.yaml

# Validate OpenAPI specification  
swagger-codegen validate -i api-specification.yaml

# Check markdown formatting
markdownlint *.md
```

## Common Tasks

### Adding New API Endpoints
1. Update `api-specification.yaml` with OpenAPI definitions
2. Document business logic in `business-logic.md` if applicable  
3. Update architecture diagrams in `architecture.md`
4. Add to migration checklist in `migration-guide.md`

### Modifying Business Rules
1. **First** verify change won't break production system compatibility
2. Update `business-logic.md` with detailed logic
3. Update corresponding API contracts in `api-specification.yaml`
4. Document architectural impact in `architecture.md`

### Schema Changes
1. Update `database-schema.sql` with DDL changes
2. Update Prisma model definitions in documentation
3. Verify API specification reflects schema changes
4. Add migration steps to `migration-guide.md`

## Critical Warnings

### Data Integrity
- Never suggest changes that would lose existing PTO data
- All business logic changes must maintain backward compatibility
- Employee email uniqueness is the primary data constraint

### Production Impact
- This system manages payroll-critical PTO data for medical staff
- Downtime directly impacts patient care scheduling
- All migrations must support zero-downtime deployment

### Compliance Requirements
- Medical practice requires full audit trails
- PTO calculations affect payroll and compliance
- Email notifications are legally required for employment records

## Support Context

When assisting with this documentation:
1. **Accuracy is paramount** - this guides production system development  
2. **Preserve all business logic** exactly as specified
3. **Maintain technical consistency** across all documentation files
4. **Cross-reference changes** between related documentation
5. **Validate assumptions** against existing business rules

Remember: This documentation serves as the single source of truth for a critical medical practice system migration.