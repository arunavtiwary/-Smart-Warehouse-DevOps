pipeline {
    agent any

    triggers {
        pollSCM('H/2 * * * *')
    }

    environment {
        IMAGE_NAME = "arunavtiwary/smart-warehouse"
        IMAGE_TAG  = "${BUILD_NUMBER}"
        EC2_USER   = "${EC2_USER ?: 'ubuntu'}"
        EC2_HOST   = "${EC2_HOST ?: '54.145.36.212'}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Lint') {
            steps {
                sh 'python3 -m venv .venv'
                sh '. .venv/bin/activate && pip install -r requirements.txt'
                sh '. .venv/bin/activate && flake8 app tests entrypoint.py run.py'
            }
        }

        stage('Test') {
            steps {
                sh '. .venv/bin/activate && pytest --cov=app --cov-report=term-missing -q'
            }
        }

        stage('Build image') {
            steps {
                sh 'docker build -t $IMAGE_NAME:$IMAGE_TAG -t $IMAGE_NAME:latest .'
            }
        }

        stage('Smoke test') {
            steps {
                sh '''docker run --rm $IMAGE_NAME:$IMAGE_TAG python -c "from app import create_app; a=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://'}); r=a.test_client().get('/health'); assert r.status_code==200, r.status_code; print('health:', r.get_json())"'''
            }
        }

        stage('Push to Docker Hub') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub-credentials',
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_PASS'
                )]) {
                    sh 'echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin'
                    sh 'docker push $IMAGE_NAME:$IMAGE_TAG'
                    sh 'docker push $IMAGE_NAME:latest'
                    sh 'docker logout'
                }
            }
        }

        stage('Deploy to EC2') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'ec2-ssh-key',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh '''
                        ssh -i "$SSH_KEY" -o StrictHostKeyChecking=no "${SSH_USER:-$EC2_USER}@$EC2_HOST" \
                          "sudo docker service update --image $IMAGE_NAME:$IMAGE_TAG warehouse_backend"
                    '''
                }
            }
        }

        stage('Health check & rollback') {
            steps {
                script {
                    try {
                        sh '''
                            for i in 1 2 3 4 5 6; do
                                if curl -fsS "http://$EC2_HOST:8080/health" | grep -q '"ok"'; then
                                    echo "Deployment healthy!"
                                    exit 0
                                fi
                                sleep 5
                            done
                            echo "Health check failed after deploy!"
                            exit 1
                        '''
                    } catch (err) {
                        withCredentials([sshUserPrivateKey(
                            credentialsId: 'ec2-ssh-key',
                            keyFileVariable: 'SSH_KEY',
                            usernameVariable: 'SSH_USER'
                        )]) {
                            sh '''
                                ssh -i "$SSH_KEY" -o StrictHostKeyChecking=no "${SSH_USER:-$EC2_USER}@$EC2_HOST" \
                                  "sudo docker service rollback warehouse_backend"
                            '''
                        }
                        error("Deployment failed health check and was rolled back.")
                    }
                }
            }
        }
    }

    post {
        always {
            echo 'Pipeline finished.'
        }
    }
}
