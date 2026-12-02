# DevOps concepts for viva

## MVP
Minimum Viable Product is the smallest usable version that delivers the core value. In this project, login, products, stock movement and low-stock alerts form the MVP.

## SDLC
Requirements → Design → Development → Testing → Deployment → Maintenance.

## Agile
Work is divided into small iterations. Each iteration delivers and tests a working increment.

## CALMS
- Culture: shared responsibility between development and operations.
- Automation: repeatable build, test and deployment.
- Lean: reduce waste and unnecessary handoffs.
- Measurement: use test results and monitoring metrics.
- Sharing: share code, documentation and operational knowledge.

## CI vs CD
Continuous Integration frequently merges code and runs automated checks. Continuous Delivery/Deployment automates preparing or releasing tested software.

## Docker
An image is a packaged template; a container is a running instance of an image. A volume persists data beyond a container lifecycle. A Docker network allows containers to communicate.

## Docker Compose vs Swarm vs ECS
Compose runs a multi-container application on one Docker host, mainly for local development. Swarm provides Docker-native orchestration across a cluster. ECS is AWS-managed container orchestration. Swarm and ECS are alternative deployment targets in this project.

## Nginx
Nginx acts as a reverse proxy: it accepts browser requests and forwards them to the Flask backend.

## CloudWatch
CloudWatch collects metrics and logs and can trigger alarms when configured thresholds are crossed.
