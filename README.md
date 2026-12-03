# Smart Warehouse and Inventory Management System with DevOps Automation

## Quick start (Docker Desktop required)
1. Extract the project folder.
2. Copy `.env.example` to `.env`.
3. Edit `.env` and change passwords and SECRET_KEY.
4. Open terminal in this folder.
5. Run `docker compose up --build -d`.
6. Open `http://localhost:8080`.
7. Login with username `admin` and the password in `ADMIN_PASSWORD` (default demo password: `admin123`).

Stop: `docker compose down`
Stop and delete database volume: `docker compose down -v` (this permanently deletes local database data).

## Run without Docker (development fallback)
Python 3.11+ recommended:
- `python -m venv .venv`
- Windows PowerShell: `.venv\\Scripts\\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`
- `pip install -r requirements.txt`
- Set `DATABASE_URL=sqlite:///warehouse_dev.db` and `ADMIN_PASSWORD=admin123`
- `python run.py`
- Open `http://127.0.0.1:5000`

## Run tests
`pytest -q`

## Demo login
Username: `admin`
Password: configured by `ADMIN_PASSWORD`; default demo value is `admin123`.

## Main features
Login, dashboard, product add/list/delete, supplier directory, purchase orders, stock-in/out, transaction history, automatic stock updates, low-stock alerts and optional S3 document upload.

## DevOps files
- `Dockerfile`: builds the Flask application image.
- `docker-compose.yml`: local multi-container stack with Flask, MySQL and Nginx.
- `nginx/default.conf`: reverse proxy.
- `Jenkinsfile`: CI pipeline definition.
- `docker-stack.yml`: Docker Swarm stack template.
- `aws/ecs-task-definition.json`: ECS task definition template.
- `aws/cloudwatch-agent.json`: CloudWatch agent configuration example.
- `aws/DEPLOYMENT_GUIDE.md`: AWS deployment and S3 integration runbook.
- `aws/cloudwatch-alarms.md`: CloudWatch metric/composite alarm CLI examples.
- `docs/`: report, architecture, workflow, Linux commands, viva concepts and demo checklist.

## Important implementation status
The local Docker Compose stack is the primary demonstrable deployment. Jenkins and cloud files are templates that need your own Git provider, Jenkins server, Docker registry and AWS account/credentials. No AWS resource is created by merely having these files. S3 upload functionality and actual CloudWatch alarm provisioning are future integration tasks. The test suite uses SQLite in-memory for isolated tests; the main Docker deployment uses MySQL.

## Security warning
This is a student practical demonstration, not production-ready. Change all default passwords, use a strong secret, store credentials in Jenkins/AWS secret stores, enable HTTPS, CSRF protection, rate limiting, backups and least-privilege IAM before real deployment.

