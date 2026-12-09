# AWS deployment guide (EC2 + Docker Swarm + S3 + CloudWatch)

This runbook covers the actual deployment stack used in this project: an **AWS EC2** host running **Docker Swarm** (`warehouse` stack with `backend`, `nginx`, and `mysql` services), **S3** for document/backup storage, and **CloudWatch** for EC2 monitoring.

## 1. AWS resources
1. Launch an Ubuntu EC2 instance (e.g. `t3.small` or `t3.micro`) and open TCP `8080` (or `80`/`443`) and SSH (`22`, restricted to your IP / Jenkins host).
2. Create an IAM role for the EC2 instance with least-privilege permissions for your private S3 bucket and CloudWatch agent (`CloudWatchAgentServerPolicy` + S3 `GetObject`, `PutObject`, `ListBucket`, `DeleteObject`).
3. Create a private S3 bucket with Block Public Access enabled. Set `S3_BUCKET` and `AWS_REGION`.

## 2. Configure environment variables
Set these on the deployment host (never commit secrets to Git):
- `SECRET_KEY`
- `ADMIN_PASSWORD`
- `MYSQL_DATABASE=warehouse`
- `MYSQL_USER=warehouse`
- `MYSQL_PASSWORD`
- `MYSQL_ROOT_PASSWORD`
- `S3_BUCKET`
- `AWS_REGION`
- `SESSION_COOKIE_SECURE=true` (when served behind HTTPS)

## 3. EC2 + Docker Swarm + Jenkins
- Initialize Docker Swarm on the EC2 host (`docker swarm init`) and deploy the stack (`docker stack deploy -c docker-stack.yml warehouse`).
- Store Docker Hub credentials (`dockerhub-credentials`) and EC2 SSH key (`ec2-ssh-key`) in Jenkins Credentials.
- Jenkins runs the `Jenkinsfile` pipeline and rolls out updates via `docker service update --image ... warehouse_backend`.

## 4. CloudWatch
- Install the CloudWatch Agent on the EC2 host and apply `aws/cloudwatch-agent.json`.
- Create EC2 CPU/status alarms and an SNS topic using the examples in `aws/cloudwatch-alarms.md`.

## 5. S3 application feature
The `/documents` page lists, uploads, downloads (via presigned URLs), and deletes warehouse documents in the configured private S3 bucket using `boto3` and the EC2 IAM role (falling back to local storage if `S3_BUCKET` is unset).
