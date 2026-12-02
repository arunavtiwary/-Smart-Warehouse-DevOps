# Architecture

```mermaid
flowchart TD
    U[Warehouse User] --> N[Nginx Reverse Proxy]
    N --> A[Flask Application]
    A --> DB[(MySQL Database)]
    A --> S3[AWS S3 - Optional product documents]
    G[GitHub Repository] --> J[Jenkins CI Pipeline]
    J --> T[Automated Tests]
    T --> D[Docker Image Build]
    D --> H[Docker Hub / Amazon ECR]
    H --> C[Docker Swarm or AWS ECS]
    C --> CW[CloudWatch Logs and Metrics]
```

The local demonstrator uses Docker Compose with Flask, MySQL and Nginx. Docker Swarm and ECS are separate deployment targets, not two orchestrators running the same service simultaneously.
