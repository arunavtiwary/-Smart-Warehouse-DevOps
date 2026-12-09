# Architecture

```mermaid
flowchart TD
    U[Warehouse User] --> N[Nginx Reverse Proxy]
    N --> A[Flask + Gunicorn Replicas]
    A --> DB[(MySQL 8 Database)]
    A --> S3[AWS S3 - Optional Document & Image Storage]
    G[GitHub Repository] --> J[Jenkins CI/CD Pipeline]
    J --> T[Lint & Automated Tests]
    T --> D[Docker Image Build]
    D --> H[Docker Hub]
    H --> C[AWS EC2 Docker Swarm]
    C --> CW[AWS CloudWatch Logs and Metrics]
```

Local development runs via Docker Compose (`db`, `backend`, `nginx`), while production runs on AWS EC2 using Docker Swarm (`warehouse` stack).
