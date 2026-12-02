# AWS deployment guide (requires your own AWS account and permissions)

This is a deployment runbook, not proof that resources have been created. Select one container target: ECS is the AWS-managed option; EC2 + Docker Swarm is the self-managed option. Do not deploy both just to tick boxes.

## 1. Create AWS resources
1. Select a region, e.g. `ap-south-1` (Mumbai).
2. Create an IAM role for EC2/ECS with least-privilege permissions. For ECS tasks, attach `AmazonECSTaskExecutionRolePolicy` and add only required S3 permissions.
3. Create an S3 bucket with Block Public Access enabled. Set `S3_BUCKET` and `AWS_REGION`.
4. Create an RDS MySQL database in private subnets. Allow inbound TCP 3306 only from the application security group.
5. Create an ECR repository and push the Docker image.
6. Create an ECS cluster, task definition using `ecs-task-definition.json`, and an ECS service behind an Application Load Balancer.
7. Create the CloudWatch log group `/ecs/smart-warehouse` before deploying if it is not automatically created by the execution role.

## 2. Configure the application
Set these as secrets/environment values in the deployment platform, not in source control:
- `SECRET_KEY`
- `ADMIN_PASSWORD`
- `DATABASE_URL=mysql+pymysql://USER:PASSWORD@RDS_ENDPOINT:3306/warehouse`
- `S3_BUCKET`
- `AWS_REGION`

For production, use Secrets Manager or SSM Parameter Store for database credentials.

## 3. EC2 + Jenkins option
- Launch an EC2 Linux instance for Jenkins and install Java/Jenkins using the official Jenkins instructions for the selected distribution.
- Launch a separate EC2 Linux instance for the web host, install Docker and Nginx, and restrict inbound ports.
- Configure GitHub webhook to the Jenkins endpoint, protect Jenkins with HTTPS/authentication, and store Docker Hub credentials in Jenkins Credentials with ID `dockerhub-credentials`.
- Configure Jenkins pipeline to run the included `Jenkinsfile`. Replace `YOUR_DOCKERHUB_USERNAME` first.

## 4. CloudWatch
- ECS task definition uses the `awslogs` log driver and log group `/ecs/smart-warehouse`.
- For EC2 host metrics, install the CloudWatch Agent and apply `cloudwatch-agent.json`.
- Create metric alarms for CPUUtilization, MemoryUtilization (if the relevant metric is published), disk usage and application health. Configure an SNS topic for notifications.
- CloudWatch alarms and dashboards must be created in the AWS account; a JSON configuration file alone does not create them.

## 5. S3 application feature
The `/documents` page uploads a selected file to the configured S3 bucket using boto3. The runtime must have AWS credentials through an EC2/ECS IAM role or a configured local AWS profile. Never make the bucket public for this demo.

## 6. Cost and safety
EC2, RDS, ECS load balancers, NAT gateways and data transfer may incur charges. Stop/delete resources after the practical if no longer needed. Never share AWS access keys or passwords in chat or source code.
