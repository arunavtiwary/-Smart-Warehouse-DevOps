# Changes Log

## Phase 1 - Cleanup and Fixes
- Added `SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}` in `app/__init__.py` to prevent stale MySQL connections in Docker Swarm.
- Added CSRF protection (`Flask-WTF` `CSRFProtect`) across all HTML forms and meta header, login rate limiting (`Flask-Limiter`, 5 POST attempts/minute on `/login`) with `ProxyFix`, and secure session/remember cookie flags (`HttpOnly`, `SameSite=Lax`, configurable `SESSION_COOKIE_SECURE`).
- Replaced `db.create_all()` with `Flask-Migrate` (`migrations/` with `0001_initial`) and added `entrypoint.py` using a MySQL advisory lock (`GET_LOCK`) plus baseline auto-stamping for existing live databases and idempotent seeding (`seed_initial_data()`).
- Completed `/documents` to list, upload, download (using S3 presigned URLs when `S3_BUCKET` is configured, with local storage fallback), and delete files.
- Removed ECS-only task definition files (`aws/ecs-task-definition.json`, `aws/ecs-task-definition-deployed.json`) and removed ECS-only / RDS-only claims from `README.md`, `aws/`, and `docs/`.

## Phase 2 - Real-User Features
- Added `Organization` and `AuditLog` models, plus role (`admin`, `staff`, `viewer`), `email`, `organization_id`, and `api_token` fields on `User`, and backward-compatible schema migration `0002_phase2_features` (preserving the existing `admin` user and backfilling existing data into `Default Warehouse`).
- Added `/register` for self-service organization onboarding and `/users` (`admin` only) for managing organization members and roles with per-organization data isolation.
- Upgraded `/products` with server-side search (`q`), category filter, pagination, and product image upload (S3 when `S3_BUCKET` is set, local fallback otherwise).
- Upgraded `/suppliers` with edit and delete (blocking deletion if linked to purchase orders) and linked `PurchaseOrder` to `Supplier` and `Product` via foreign keys.
- Implemented Purchase Order workflow (`Pending -> Approved -> Received`), automatically recording a stock-in movement when marked `Received`.
- Added who/what/when audit trail on stock movements (`StockTransaction.performed_by`) and a dedicated `/audit` activity log.
- Added `/reports` with stock/movement data, CSV export (`/reports/export/products.csv`), CSV import (`/reports/import/products`), and optional SMTP low-stock email alerts (`app/notifications.py`).
- Added token-authenticated REST API (`/api/token`, `/api/products`, `/api/products/<id>`, `/api/stock`, `/api/orders`, `/api/reports/summary`) and `/api-docs` token management page.

## Phase 3 - Responsive Sidebar UI, Dark Mode, and Charts
- Replaced top navbar with a responsive sidebar shell (`base.html`, `style.css`) featuring grouped navigation, mobile slide-out drawer, and a persistent Light/Dark mode toggle (`localStorage` + CSS custom properties).
- Added Chart.js visualizations via jsDelivr CDN on both Dashboard (top stock levels & 7-day movement trends) and Reports (stock vs threshold, healthy vs low-stock doughnut, movement trends).

## Phase 4 - DevOps Pipeline, Backups, and Test Suite
- Upgraded `Dockerfile` to a multi-stage build (`builder` -> `runtime`) with pinned `pip`, non-root `appuser`, `HEALTHCHECK`, and `entrypoint.py`.
- Upgraded `docker-stack.yml` with `${IMAGE_TAG:-latest}`, `replicas: 3` for `backend`, healthchecks on all services, CPU/memory resource limits, rolling update config (`parallelism: 1`, `delay: 10s`, `failure_action: rollback`), restart policies, and `mysql_data` named volume.
- Upgraded `Jenkinsfile` with Checkout, Lint (`flake8`), Test (`pytest --cov=app`), Build image, Smoke test, Push to Docker Hub (`BUILD_NUMBER` + `latest` with `dockerhub-credentials`), SSH deploy to EC2 (`ec2-ssh-key` running `docker service update ... warehouse_backend`), and HTTP health check with automatic `docker service rollback` on failure.
- Added `scripts/backup_mysql_s3.sh` for automated `mysqldump` + gzip backups to AWS S3 with cron instructions.
- Expanded test suite to 27 tests across `tests/conftest.py`, `tests/test_inventory.py`, `tests/test_auth_roles.py`, and `tests/test_routes_api.py`.
- Updated `.gitignore`, `.dockerignore`, `.flake8`, `postman_collection.json`, and `README.md`.

## UI Cleanup
- Removed the `REST API` and `Audit Log` sections/routes (`audit.html`, `api_docs.html`, `/audit`, `/api-docs`) from the web interface.
- Removed DevOps, Docker, AWS/S3, and SMTP terminology from all user-facing templates and flash messages so the UI reads as a standard business inventory application.
