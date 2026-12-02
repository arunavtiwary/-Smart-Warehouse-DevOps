pipeline {
    agent any
    triggers { pollSCM('H/2 * * * *') }
    environment {
        IMAGE_NAME = "arunavtiwary/smart-warehouse"
        IMAGE_TAG  = "${BUILD_NUMBER}"
    }
    stages {
        stage('Checkout') {
            steps { checkout scm }
        }
        stage('Install dependencies') {
            steps {
                sh 'python3 -m venv .venv'
                sh '. .venv/bin/activate && pip install -r requirements.txt'
            }
        }
        stage('Unit tests') {
            steps { sh '. .venv/bin/activate && pytest -q' }
        }
        stage('Build Docker image') {
            steps { sh 'docker build -t $IMAGE_NAME:$IMAGE_TAG -t $IMAGE_NAME:latest .' }
        }
        stage('Smoke test image') {
            steps {
                sh '''docker run --rm $IMAGE_NAME:$IMAGE_TAG python -c "from app import create_app; a=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://'}); print('health status:', a.test_client().get('/health').status_code)"'''
            }
        }
        stage('Push Docker image') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-credentials',
                    usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_PASS')]) {
                    sh 'echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin'
                    sh 'docker push $IMAGE_NAME:$IMAGE_TAG'
                    sh 'docker push $IMAGE_NAME:latest'
                    sh 'docker logout'
                }
            }
        }
    }
    post { always { echo 'Pipeline finished.' } }
}