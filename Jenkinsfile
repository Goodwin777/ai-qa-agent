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
                    export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
                    if ! command -v uv >/dev/null 2>&1; then
                        curl -LsSf https://astral.sh/uv/install.sh | sh
                    fi
                    uv venv --python 3.11 ${VENV_DIR}
                    uv pip install --python ${VENV_DIR}/bin/python -r requirements.txt
                    ${VENV_DIR}/bin/playwright install chromium
                '''
            }
        }

        stage('Generate Tests') {
            steps {
                withCredentials([string(credentialsId: 'GEMINI_API_KEY', variable: 'GEMINI_API_KEY')]) {
                    sh '''
                        ${VENV_DIR}/bin/python generate_test.py
                    '''
                }
            }
        }

        stage('Run Tests') {
            steps {
                sh '''
                    ${VENV_DIR}/bin/pytest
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