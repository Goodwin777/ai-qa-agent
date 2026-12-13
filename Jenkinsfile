pipeline {
    agent any

    environment {
        VENV_DIR = '.venv'
        PYTHONUNBUFFERED = '1'
    }

    stages {
        stage('Setup Environment') {
            steps {
                sh '''
                    python3 -m venv ${VENV_DIR}
                    . ${VENV_DIR}/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements.txt
                    playwright install chromium
                '''
            }
        }

        stage('Generate Tests') {
            steps {
                withCredentials([string(credentialsId: 'GEMINI_API_KEY', variable: 'GEMINI_API_KEY')]) {
                    sh '''
                        . ${VENV_DIR}/bin/activate
                        python generate_test.py
                    '''
                }
            }
        }

        stage('Run Tests') {
            steps {
                sh '''
                    . ${VENV_DIR}/bin/activate
                    pytest
                '''
            }
        }
    }

    post {
        always {
            cleanWs()
        }
    }
}