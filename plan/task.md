# Consultancy Management Backend Tasks

- [x] 1. Core Models and Schemas Refactor
  - [x] Fix syntax errors in `models.py` and finalize schema.
  - [x] Update `schemas.py` with robust Pydantic validations.
- [ ] 2. Database and Alembic Initialization
  - [ ] Initialize Python environment and Alembic.
  - [ ] Configure `alembic.ini` and `env.py` for PostgreSQL.
  - [ ] Generate initial database migrations.
- [x] 3. Services and Core Logic
  - [x] Abstract a `StorageService` (uses local now, prepared for S3 later).
  - [x] Create `AuthService` and `NotificationService`.
- [x] 4. Routers and Endpoints implementation
  - [x] Implement `auth` routers.
  - [x] Implement `admin` routers (user management, global forms).
  - [x] Implement `consultant` routers (forms, assignments, reviews).
  - [x] Implement `client` routers.
- [x] 5. FastAPI Application Assembly
  - [x] Refactor `main.py` to include all routers and production configurations (CORS, centralized err handling).
