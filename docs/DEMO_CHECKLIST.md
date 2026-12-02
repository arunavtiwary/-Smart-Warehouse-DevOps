# Practical demonstration checklist

## Local application
- [ ] Start containers with `docker compose up --build -d`
- [ ] Open http://localhost:8080
- [ ] Login using configured demo credentials
- [ ] Add a product with a unique SKU
- [ ] Record stock IN and show quantity increase
- [ ] Record stock OUT and show quantity decrease
- [ ] Attempt stock OUT greater than available quantity and show rejection
- [ ] Show low-stock alert on dashboard
- [ ] Add supplier and purchase order
- [ ] Open http://localhost:8080/health

## Docker
- [ ] `docker compose ps`
- [ ] `docker image ls`
- [ ] `docker volume ls`
- [ ] `docker network ls`
- [ ] `docker compose logs backend`

## Tests
- [ ] `python -m pip install -r requirements.txt`
- [ ] `pytest -q`

## Jenkins
- [ ] Configure Git repository in Jenkins
- [ ] Configure Docker Hub credential ID `dockerhub-credentials`
- [ ] Replace `YOUR_DOCKERHUB_USERNAME` in Jenkinsfile
- [ ] Run pipeline and inspect stage results

## AWS
- [ ] Configure AWS account and IAM roles
- [ ] Create RDS MySQL instance and security groups
- [ ] Create S3 bucket
- [ ] Create ECR repository and ECS cluster/service
- [ ] Configure CloudWatch log group and alarms
- [ ] Do not claim deployment until these steps have actually succeeded
