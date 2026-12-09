# Practical demonstration checklist

## Local application
- [ ] Start containers with `docker compose up --build -d`
- [ ] Open `http://localhost:8080`
- [ ] Login using configured admin credentials
- [ ] Add a product with a unique SKU
- [ ] Record stock IN and show quantity increase
- [ ] Record stock OUT and show quantity decrease
- [ ] Attempt stock OUT greater than available quantity and show rejection
- [ ] Show low-stock alert on dashboard
- [ ] Add supplier and purchase order
- [ ] Upload, list, and download a document on `/documents`
- [ ] Open `http://localhost:8080/health`

## Docker
- [ ] `docker compose ps`
- [ ] `docker image ls`
- [ ] `docker volume ls`
- [ ] `docker network ls`
- [ ] `docker compose logs backend`

## Tests
- [ ] `pytest -q`

## Jenkins & Swarm on EC2
- [ ] Verify Jenkins pipeline stages in `Jenkinsfile`
- [ ] Verify Swarm stack on EC2 (`docker service ls`)
- [ ] Verify CloudWatch EC2 metrics and alarms
