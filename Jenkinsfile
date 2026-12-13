pipeline {
    agent any

    parameters {
        string(name: 'TARGET_URL', defaultValue: 'https://the-internet.herokuapp.com/login', description: 'URL для генерации тестов')
        string(name: 'SCENARIO', defaultValue: 'Verify successful login with valid credentials (tomsmith / SuperSecretPassword!) and an error message with an invalid password', description: 'Опциональный сценарий')
        string(name: 'TESTS_COUNT', defaultValue: '2', description: 'Опциональное количество тестов')
        string(name: 'TEST_NAMES', defaultValue: 'test_login_success, test_login_invalid_password', description: 'Опциональные имена тестов')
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
                    uv venv --python 3.11 "${VENV_DIR}"
                    uv pip install --python "${VENV_DIR}/bin/python" -r requirements.txt
                    "${VENV_DIR}/bin/playwright" install chromium
                '''
            }
        }

        stage('Generate Tests') {
            steps {
                withCredentials([string(credentialsId: 'GEMINI_API_KEY', variable: 'GEMINI_API_KEY')]) {
                    sh '''
                        set -- --url "${TARGET_URL}"
                        [ -n "${SCENARIO}" ] && set -- "$@" --scenario "${SCENARIO}"
                        [ -n "${TESTS_COUNT}" ] && set -- "$@" --tests-count "${TESTS_COUNT}"
                        [ -n "${TEST_NAMES}" ] && set -- "$@" --test-names "${TEST_NAMES}"
                        [ -n "${CASES}" ] && set -- "$@" --cases "${CASES}"
                        [ -n "${HTML}" ] && set -- "$@" --html "${HTML}"
                        [ -n "${OUT_DIR}" ] && set -- "$@" --out "${OUT_DIR}"
                        "${VENV_DIR}/bin/python" generate_test.py "$@"
                    '''
                }
            }
        }

        stage('Run Generated Tests') {
            steps {
                withCredentials([string(credentialsId: 'GEMINI_API_KEY', variable: 'GEMINI_API_KEY')]) {
                    catchError(buildResult: 'UNSTABLE', stageResult: 'FAILURE') {
                        sh '''
                            mkdir -p reports
                            set -o pipefail
                            TARGET_TESTS="${OUT_DIR:-tests}"
                            "${VENV_DIR}/bin/pytest" "${TARGET_TESTS}" 2>&1 | tee reports/pytest.log
                        '''
                    }
                }
            }
        }

        stage('Run Tests') {
            steps {
                withCredentials([string(credentialsId: 'GEMINI_API_KEY', variable: 'GEMINI_API_KEY')]) {
                    catchError(buildResult: 'UNSTABLE', stageResult: 'FAILURE') {
                        sh '''
                            mkdir -p reports
                            set -o pipefail
                            "${VENV_DIR}/bin/pytest" --ignore=generate_test.py 2>&1 | tee -a reports/pytest.log
                        '''
                    }
                }
            }
        }

        stage('Analyze Failure') {
            when {
                expression { currentBuild.currentResult == 'UNSTABLE' || currentBuild.currentResult == 'FAILURE' }
            }
            steps {
                withCredentials([string(credentialsId: 'GEMINI_API_KEY', variable: 'GEMINI_API_KEY')]) {
                    sh '''
                        "${VENV_DIR}/bin/python" analyze_failure.py --log reports/pytest.log
                    '''
                }
            }
        }

        stage('Fix & Re-run Tests') {
            when {
                expression { currentBuild.currentResult == 'UNSTABLE' || currentBuild.currentResult == 'FAILURE' }
            }
            steps {
                withCredentials([string(credentialsId: 'GEMINI_API_KEY', variable: 'GEMINI_API_KEY')]) {
                    sh '''
                        "${VENV_DIR}/bin/python" fix_test.py --log reports/pytest.log --tests-dir tests
                        "${VENV_DIR}/bin/pytest" --ignore=generate_test.py
                    '''
                    script {
                        currentBuild.result = 'SUCCESS'
                    }
                }
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'reports/pytest.log', allowEmptyArchive: true
            cleanWs()
        }
    }
}