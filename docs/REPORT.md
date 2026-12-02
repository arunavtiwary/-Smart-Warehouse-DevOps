# Smart Warehouse and Inventory Management System with DevOps Automation

## Abstract
The Smart Warehouse and Inventory Management System is a web-based application designed to organise product records, supplier information, stock movements and purchase orders. It provides a central dashboard, records stock-in and stock-out transactions, updates inventory quantities and identifies products at or below their minimum stock level. The project also demonstrates DevOps practices through source control, automated testing, Docker containerisation, reverse proxy configuration, CI/CD pipeline definition and cloud deployment configuration.

## 1. Introduction
Warehouse operations require accurate product records and timely visibility of stock. Manual records can cause delayed updates and difficulty identifying low-stock products. This project provides a centralised application for basic warehouse inventory operations.

## 2. Problem Statement
A small warehouse needs a simple system to maintain product and supplier details, record goods received and dispatched, track inventory balances and identify items requiring replenishment.

## 3. Objectives
- Develop a web-based warehouse inventory application using Python and Flask.
- Store product, supplier, stock transaction and purchase order information in a relational database.
- Automatically update stock quantities after stock movements.
- Prevent stock-out transactions that exceed available stock.
- Display low-stock products on the dashboard.
- Demonstrate DevOps workflow using Git, Jenkins, Docker, Nginx and cloud deployment configurations.
- Introduce monitoring and logging through CloudWatch configuration.

## 4. Technology Stack
| Technology | Purpose |
|---|---|
| Python / Flask | Backend application |
| Python OOP | Models and inventory service logic |
| HTML / CSS | User interface |
| MySQL | Relational database in Docker Compose |
| SQLite | Isolated automated test database |
| Git / GitHub | Version control and source repository |
| Jenkins | CI pipeline definition |
| Docker | Container image and runtime |
| Docker Compose | Local multi-container environment |
| Docker Swarm | Container orchestration configuration |
| Nginx | Reverse proxy |
| AWS EC2 / ECS | Cloud compute and container deployment targets |
| AWS RDS | Managed MySQL target |
| AWS S3 / boto3 | Optional warehouse document upload |
| CloudWatch | Logs, metrics and alarms configuration |
| Postman | Manual API testing |

## 5. Functional Modules
### Authentication
A demonstration administrator login is provided. Passwords are stored as hashes using Werkzeug.

### Product Management
Users can add products with a unique SKU, category, opening stock, minimum stock and unit price. Products are listed in a table and can be deleted when no transaction history exists.

### Inventory Management
Stock IN increases product quantity. Stock OUT decreases product quantity. The service rejects zero/negative quantities and prevents stock-out beyond available inventory. Each successful movement is stored in the transaction history.

### Low-stock Alert
The dashboard identifies products where available quantity is less than or equal to the configured minimum stock.

### Supplier Management
Supplier name, contact number and email are stored.

### Purchase Orders
A basic purchase order register records supplier, item description, quantity and pending status.

## 6. System Architecture
The local deployment uses Nginx as a reverse proxy in front of the Flask application. Flask connects to MySQL. Docker Compose starts the application, database and Nginx in a private Docker network. A named volume persists MySQL data.

The Jenkinsfile describes checkout, dependency installation, unit tests, Docker image build and Docker Hub push stages. Docker Swarm and AWS ECS configurations are provided as alternative orchestration/deployment targets.

## 7. Database Design
- User: id, username, password_hash.
- Product: id, name, SKU, category, quantity, minimum stock, unit price.
- Supplier: id, name, contact, email.
- StockTransaction: id, product_id, transaction_type, quantity, note, created_at.
- PurchaseOrder: id, supplier_name, item_description, quantity, status, created_at.

Relationship: One product can have many stock transactions. Each transaction references one product.

## 8. DevOps Workflow
1. Developer commits source code to Git.
2. Jenkins checks out the repository.
3. Jenkins installs Python dependencies.
4. Automated tests validate inventory logic.
5. Jenkins builds a Docker image.
6. On the main branch, Jenkins can authenticate to Docker Hub using stored Jenkins credentials and push the image.
7. The image can be deployed to Docker Swarm or AWS ECS.
8. CloudWatch can collect application logs and infrastructure metrics.

## 9. Testing
Automated tests cover stock-in quantity updates, stock-out quantity updates and rejection of stock-out when stock is insufficient. Additional manual tests should cover login, product creation, supplier creation, order creation and browser navigation.

## 10. Syllabus Mapping
| Unit | Syllabus topics | Project evidence |
|---|---|---|
| I | Python basics, data structures, functions, OOP, networking | Flask code, model classes, InventoryService, HTTP routes |
| II | MVP, SDLC, Agile, DevOps, CALMS, Linux | MVP modules, workflow documentation, Linux command guide |
| III | AWS, EC2, S3, RDS, Jenkins, CI/CD, CloudWatch | ECS task definition, CloudWatch agent config, Jenkinsfile, AWS deployment guide |
| IV | Docker images, containers, volumes, networking | Dockerfile, Compose, MySQL named volume and private network |
| V | Swarm, orchestration, Nginx, scaling, ECS | Swarm stack, Nginx reverse proxy, ECS task definition |
| VI | Monitoring, metrics, logs, alarms | CloudWatch agent configuration and monitoring guide |

## 11. Limitations and Honest Implementation Status
The local application is designed to run with Docker Compose and MySQL. The automated tests use an isolated SQLite test database. Jenkinsfile and AWS configuration files are supplied but require a configured Jenkins server, repository, Docker Hub credentials, AWS account, IAM roles, networking and service provisioning before a real cloud deployment can be claimed. The application includes an optional `/documents` upload route using boto3; it requires an S3 bucket and AWS credentials/IAM role. CloudWatch alarm provisioning is supplied as AWS CLI examples and must be executed in the AWS account.

## 12. Future Scope
- Role-based access for administrators and warehouse staff.
- Barcode/QR scanning.
- Supplier-linked purchase orders and goods receipt.
- Exportable stock reports.
- S3 document upload integration.
- Production AWS deployment with secrets management, HTTPS, backups and alarms.

## 13. Conclusion
The project demonstrates a practical warehouse inventory workflow and connects application development with key DevOps concepts. The local multi-container environment provides a reproducible demonstration, while Jenkins, Swarm and AWS configuration files provide a foundation for further deployment and automation.
