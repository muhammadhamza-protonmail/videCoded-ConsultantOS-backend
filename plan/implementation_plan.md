# Consultancy Management Backend Implementation Plan

Provide a robust FastAPI backend structure for the Consultancy Management Application, enabling role-based access, dynamic forms, secure document uploading, and assignments between consultants and clients.

## User Review Required

> [!IMPORTANT]
> The current `Staging 2/backend` codebase contains a few syntax and structural errors (e.g., incomplete code lines in `models.py`, `routes/client.py`). I will be replacing/refactoring them to establish a clean and robust architecture.
> Please review the planned structure and API routes.

## Proposed Changes

### 1. Database & Models Definition
We will clean up `models.py` to fix existing syntax errors and make sure all required fields are present.

#### [MODIFY] [models.py](file:///c:/Websites/Factory%20Management%20System%20-%20Copy/Staging%202/backend/models.py)
- **Fix Syntax Issues**: Remove weird string characters and fix missing brackets from relationships.
- **Update Relationships**: Define proper ORM relationships between `User`, `Form`, `Assignment`, and `Document`.
- **Add Fields**: Ensure all required columns for tracking statuses (Not Started, In Progress, Submitted) and document workflows (Pending, Approved, Rejected) exist.

### 2. Configurations & Alembic
Using Alembic for database migrations so we can incrementally add tables and fields.

#### [NEW] alembic.ini & alembic/ folder
- Initialize Alembic environment.
- Update `env.py` to source `models.Base` to automatically generate migrations based on our SQLAlchemy models.

### 3. API Routers
We will break down the features into modular routers.

#### [NEW] [routes/auth.py](file:///c:/Websites/Factory%20Management%20System%20-%20Copy/Staging%202/backend/routes/auth.py)
- Routes for user login (`/login`) and signup (`/signup`).
- JWT token generation and verification.

#### [NEW] [routes/admin.py](file:///c:/Websites/Factory%20Management%20System%20-%20Copy/Staging%202/backend/routes/admin.py)
- Admin capabilities: user management, global form templates, and system analytics.

#### [NEW] [routes/consultant.py](file:///c:/Websites/Factory%20Management%20System%20-%20Copy/Staging%202/backend/routes/consultant.py)
- Endpoints to create dynamic forms, assign clients, track progress, and review uploaded documents.

#### [MODIFY] [routes/client.py](file:///c:/Websites/Factory%20Management%20System%20-%20Copy/Staging%202/backend/routes/client.py)
- Fix the existing incomplete code.
- Provide endpoints to view assigned forms, upload documents, and check statuses.

### 4. Application Core

#### [MODIFY] [main.py](file:///c:/Websites/Factory%20Management%20System%20-%20Copy/Staging%202/backend/main.py)
- Wire up the new routers.
- Add CORS middleware so the Next.js frontend can connect later.

#### [MODIFY] [schemas.py](file:///c:/Websites/Factory%20Management%20System%20-%20Copy/Staging%202/backend/schemas.py)
- Enhance Pydantic validations, keeping schemas tightly aligned with the models.

## Open Questions

> [!WARNING]
> - Do you already have a running PostgreSQL instance for the development, or should I default to SQLite for local development so we don't block progress, and we can switch the URL to PostgreSQL later? (PostgreSQL is mentioned in your requirements).
> - For document uploads, should we store them directly on the local filesystem (`/uploads`) for now, or prepare the architecture for AWS S3/Cloud Storage?

## Verification Plan

### Automated Tests
- We will start the FastAPI development server and verify the OpenAPI Docs (`/docs`) load correctly without startup errors.
- Test database migrations by running the initial Alembic scripts.

### Manual Verification
- Manually run unit/endpoint tests or use the Swagger UI to create a user and ensure they receive the proper auth token.
