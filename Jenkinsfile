pipeline {
    agent any

    parameters {
        string(name: 'TARGET_URL', defaultValue: 'https://example.com', description: 'URL для генерации тестов')
        string(name: 'SCENARIO', defaultValue: '', description: 'Опциональный сценарий')
        string(name: 'TESTS_COUNT', defaultValue: '', description: 'Опциональное количество тестов')
        string(name: 'TEST_NAMES', defaultValue: '', description: 'Опциональные имена тестов')
        string(name: 'CASES', defaultValue: '', description: 'Опциональные тест-кейсы')
        string(name: 'HTML', defaultValue: '', description: 'Опциональный путь/флаг HTML')
        string(name: 'OUT_DIR', defaultValue: '', description: 'Опциональная директория вывода')
    }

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
                        ARGS="--url '${TARGET_URL}'"
                        [ -n "${SCENARIO}" ] && ARGS="$ARGS --scenario '${SCENARIO}'"
                        [ -n "${TESTS_COUNT}" ] && ARGS="$ARGS --tests-count '${TESTS_COUNT}'"
                        [ -n "${TEST_NAMES}" ] && ARGS="$ARGS --test-names '${TEST_NAMES}'"
                        [ -n "${CASES}" ] && ARGS="$ARGS --cases '${CASES}'"
                        [ -n "${HTML}" ] && ARGS="$ARGS --html '${HTML}'"
                        [ -n "${OUT_DIR}" ] && ARGS="$ARGS --out '${OUT_DIR}'"
                        ${VENV_DIR}/bin/python generate_test.py $ARGS
                    '''
                }
            }
        }

        stage('Run Tests') {
            steps {
                withCredentials([string(credentialsId: 'GEMINI_API_KEY', variable: 'GEMINI_API_KEY')]) {
                    sh '''
                        ${VENV_DIR}/bin/pytest
                    '''
                }
            }
        }
    }

    post {
        always {
            cleanWs()
        }
    }
}