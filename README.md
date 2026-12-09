# Smart Warehouse and Inventory Management System with DevOps Automation

## Quick start (Docker Desktop required)
1. Copy `.env.example` to `.env` and update `SECRET_KEY` and passwords.
2. Run `docker compose up --build -d`.
3. Open `http://localhost:8080`.
4. Login with username `admin` and the password in `ADMIN_PASSWORD` (default demo password: `admin123`).

Stop: `docker compose down`  
Stop and delete database volume: `docker compose down -v` (permanently deletes local database data).

## Run without Docker (development fallback)
Python 3.12+ recommended:
- `python -m venv .venv`
- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`
- `pip install -r requirements.txt`
- Set `DATABASE_URL=sqlite:///warehouse_dev.db` and `ADMIN_PASSWORD=admin123`
- `flask db upgrade`
- `flask seed`
- `python run.py`
- Open `http://127.0.0.1:5000`

## Run tests & lint
```bash
flake8 app tests entrypoint.py run.py
pytest --cov=app --cov-report=term-missing -q
```

## Main features
- **Multi-user & RBAC:** Registration (`/register`), login with rate limiting (`/login`), team & role management (`/users`: `admin`, `staff`, `viewer`), and per-organization data isolation.
- **Security:** `Flask-WTF` CSRF protection on all forms, `HttpOnly`/`SameSite=Lax` cookies, optional `SESSION_COOKIE_SECURE=true` for HTTPS, and `ProxyFix`.
- **Dashboard & Reports:** KPI cards, Chart.js stock/movement visualizations, `/reports` analytics, CSV product import/export, and optional SMTP low-stock email alerts.
- **Products:** Add, edit, delete, search (`?q=`), category filter, pagination, and product image upload (AWS S3 when `S3_BUCKET` is configured, local fallback otherwise).
- **Suppliers & Purchase Orders:** Full supplier CRUD linked by foreign key to purchase orders, with `Pending -> Approved -> Received` workflow (marking `Received` records an automatic stock-in).
- **Stock & Audit Log:** IN/OUT movements with negative-stock validation, `performed_by` tracking, and chronological `/audit` activity log.
- **Documents (`/documents`):** List, upload, download (S3 presigned URLs or local fallback), and delete documents.
- **REST API (`/api-docs`):** Token authentication (`POST /api/token`, `Authorization: Bearer <token>` or `X-API-Token`) for `/api/products`, `/api/stock`, `/api/orders`, and `/api/reports/summary`.
- **UI:** Responsive sidebar navigation, mobile drawer, empty states, and Light/Dark theme toggle.

## DevOps files
- `Dockerfile`: multi-stage Python 3.12-slim build with non-root `appuser` and `/health` healthcheck.
- `entrypoint.py`: race-safe MySQL advisory lock (`GET_LOCK`) around `Flask-Migrate` upgrades (including baseline stamping for live databases) and idempotent seeding.
- `docker-compose.yml`: local multi-container stack (`db`, `backend`, `nginx`).
- `docker-stack.yml`: AWS EC2 Docker Swarm stack (`warehouse` stack with `backend` replicas=3, `nginx`, `mysql`, healthchecks, resource limits, rolling update with automatic rollback, and `mysql_data` volume).
- `nginx/default.conf`: reverse proxy forwarding traffic to `backend:5000`.
- `Jenkinsfile`: Checkout -> Lint (`flake8`) -> Test (`pytest` with coverage) -> Build -> Smoke test -> Push (`BUILD_NUMBER` + `latest` via `dockerhub-credentials`) -> SSH Deploy to EC2 (`ec2-ssh-key`) -> Health check & automatic rollback.
- `scripts/backup_mysql_s3.sh`: `mysqldump` gzipped backup to AWS S3 with cron instructions.
- `aws/`: EC2 CloudWatch agent config, CloudWatch alarms CLI examples, and deployment guide.

## MySQL Backup Cron (on EC2)
See [scripts/backup_mysql_s3.sh](scripts/backup_mysql_s3.sh) for full instructions. Example daily 02:00 UTC cron:
```cron
0 2 * * * S3_BUCKET=your-private-bucket-name MYSQL_USER=warehouse MYSQL_PASSWORD=warehousepass MYSQL_DATABASE=warehouse /home/ubuntu/Smart_Warehouse_DevOps_Project/scripts/backup_mysql_s3.sh >> /var/log/warehouse_backup.log 2>&1
```

## Implemented stack
- **Application:** Flask, Flask-SQLAlchemy (`pool_pre_ping`, `pool_recycle`), Flask-Migrate, Flask-Login, Flask-WTF, Flask-Limiter, Gunicorn
- **Database:** MySQL 8 with persistent Docker volume (`mysql_data`)
- **Proxy & Orchestration:** Nginx reverse proxy, local Docker Compose, and AWS EC2 Docker Swarm (`warehouse_backend`, `warehouse_nginx`, `warehouse_mysql`)
- **CI/CD & Cloud:** Jenkins pipeline, Docker Hub, AWS S3, and AWS CloudWatch (Prometheus and Grafana are intentionally not included)
