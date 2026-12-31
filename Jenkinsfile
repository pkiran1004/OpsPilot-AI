// Linux/WSL Jenkins agent labelled opspilot: Python 3.12, Node 24, Docker CLI + daemon.
// Docker access is privileged; use a dedicated trusted build agent, never arbitrary PR code.
pipeline {
    agent { label 'opspilot' }
    options {
        timestamps()
        disableConcurrentBuilds()
        timeout(time: 40, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '15'))
    }
    environment {
        IMAGE_TAG = "opspilot-ai:jenkins-${BUILD_NUMBER}"
    }
    stages {
        stage('Checkout') { steps { checkout scm } }
        stage('Validate') {
            parallel {
                stage('Backend') {
                    steps {
                        sh 'python3 -m venv .venv-ci && .venv-ci/bin/pip install -r requirements-dev.txt'
                        sh '.venv-ci/bin/python -m pip check && .venv-ci/bin/python -m ruff check --isolated --select F backend tests migrations'
                        sh '.venv-ci/bin/python -m pytest -q --junitxml=pytest-results.xml'
                    }
                    post { always { junit allowEmptyResults: true, testResults: 'pytest-results.xml' } }
                }
                stage('Dashboard') {
                    steps { dir('frontend/react-app') { sh 'npm ci && npm run lint && npm run build' } }
                }
            }
        }
        stage('Build image') { steps { sh 'docker build --pull -t "$IMAGE_TAG" .' } }
        stage('Smoke test') {
            steps {
                sh '''
                    set -eu
                    name="opspilot-jenkins-$BUILD_NUMBER"
                    trap 'docker rm -f "$name" >/dev/null 2>&1 || true' EXIT
                    docker run -d --name "$name" -e OPSPILOT_JWT_SECRET="$(.venv-ci/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))')" "$IMAGE_TAG"
                    for n in $(seq 1 40); do
                        if docker exec "$name" python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/ready', timeout=3)"; then break; fi
                        sleep 2
                    done
                    docker exec "$name" python -c "import urllib.request; [urllib.request.urlopen('http://127.0.0.1:8000'+p, timeout=3) for p in ['/ready','/ui/','/metrics']]"
                '''
            }
        }
        stage('Security gate') {
            steps {
                sh '''
                    set -eu
                    docker save "$IMAGE_TAG" -o "$WORKSPACE/opspilot-ci.tar"
                    docker run --rm -v "$WORKSPACE/opspilot-ci.tar:/image.tar:ro" aquasec/trivy:0.66.0 image --input /image.tar --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1
                '''
            }
        }
    }
    post {
        always {
            sh 'rm -f opspilot-ci.tar'
        }
    }
}
