# Viva Preparation - Smart Warehouse and Inventory Management System with DevOps Automation

## Project questions

**1. What is the objective of your project?**  
To manage warehouse products, suppliers, stock movements and purchase orders, while demonstrating a DevOps workflow for testing, containerisation, deployment and monitoring.

**2. What problem does it solve?**  
It reduces manual inventory tracking errors by keeping product quantities updated when goods are received or dispatched and showing low-stock items.

**3. What is the MVP?**  
The minimum viable product is the smallest useful release. Here it includes login, product records, stock-in/out, quantity updates and low-stock alerts.

**4. Why did you use Flask?**  
Flask is a lightweight Python web framework. It provides URL routing and request handling without forcing a large framework structure.

**5. Where is OOP used?**  
The application uses model classes such as Product, Supplier, User and StockTransaction. InventoryService groups inventory business logic into a class.

**6. What happens during stock-in?**  
The system validates a positive quantity, increases the product quantity and stores a StockTransaction record in the database.

**7. What happens during stock-out?**  
The system checks available stock. If enough stock exists, it decreases the quantity and stores the transaction. Otherwise, it rejects the operation.

**8. What is a relational database?**  
A database that stores data in related tables. A stock transaction references its product through a foreign key.

**9. What is MySQL used for?**  
It stores persistent product, user, supplier, transaction and purchase-order data in the Docker Compose deployment.

**10. What is DevOps?**  
A culture and set of practices that improve collaboration and automate software build, test, release and operation.

**11. Explain CALMS.**  
Culture, Automation, Lean, Measurement and Sharing. These principles guide continuous improvement between development and operations.

**12. What is CI/CD?**  
Continuous Integration automatically checks changes when code is integrated. Continuous Delivery/Deployment automates preparing or releasing validated software.

**13. What does Jenkins do in this project?**  
The Jenkinsfile defines checkout, dependency installation, automated testing, Docker image building and Docker Hub publishing stages.

**14. What is Docker?**  
Docker packages an application and its dependencies into an image that can run consistently as a container.

**15. Difference between image and container?**  
An image is the packaged template. A container is a running instance created from that image.

**16. Why use Docker Compose?**  
It defines and starts multiple related containers together. This project uses it for Flask, MySQL and Nginx.

**17. Why use a Docker volume?**  
The MySQL named volume keeps database files when the database container is recreated.

**18. What is Docker Swarm?**  
A Docker-native container orchestration mode that manages services and replicas across a cluster of Docker nodes.

**19. What is ECS?**  
Amazon Elastic Container Service is AWS's managed container orchestration service. In this project, ECS is an alternative cloud deployment target to self-managed Docker Swarm.

**20. What is Nginx doing?**  
It acts as a reverse proxy, accepting incoming HTTP requests and forwarding them to the Flask backend service.

**21. What is AWS EC2?**  
A virtual server service used to run workloads such as a Jenkins server or a self-managed web host.

**22. What is AWS RDS?**  
A managed relational database service. The application can connect to an RDS MySQL endpoint through its DATABASE_URL configuration.

**23. What is AWS S3?**  
Object storage. The optional Documents page uses boto3 to upload warehouse documents to a configured private S3 bucket.

**24. What is CloudWatch?**  
An AWS monitoring service for collecting metrics and logs, creating dashboards and triggering alarms.

**25. What is a metric alarm?**  
An alarm watches a metric against a threshold for a specified number of evaluation periods and changes state when the condition is met.

**26. What is a composite alarm?**  
An alarm that combines the states of other alarms using logical rules such as AND or OR.

**27. What is the difference between Compose, Swarm and ECS?**  
Compose runs multi-container applications, commonly on one host. Swarm orchestrates containers across Docker nodes. ECS is an AWS-managed orchestration platform.

**28. What is a reverse proxy?**  
A server that receives client requests and forwards them to one or more backend servers. It can centralise routing and support load balancing.

**29. How did you test the project?**  
The included pytest tests check stock-in, stock-out and prevention of stock-out beyond available quantity. Browser checks cover the UI and CRUD workflows.

**30. What are the current limitations?**  
A real Jenkins server, AWS infrastructure, ECS service, RDS instance, S3 bucket and CloudWatch alarms require account setup and deployment. The project includes configuration and runbooks but those resources must not be claimed as deployed until verified.

## Demonstration script
1. Login as admin.
2. Show the dashboard and the seeded low-stock item.
3. Add a new product.
4. Record stock-in and show the increased quantity.
5. Record stock-out and show the reduced quantity.
6. Attempt to issue more stock than available and show the validation message.
7. Add a supplier and purchase order.
8. Open the S3 Documents page and explain that upload becomes active when a private bucket and AWS IAM role are configured.
9. Show Docker Compose services and logs.
10. Show the Jenkinsfile, Swarm stack, ECS task definition and CloudWatch configuration files.
