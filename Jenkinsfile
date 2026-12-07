// CSC336 DevOps Assignment 3 - CI/CD pipeline
// Runs on Jenkins 2.580.3 + Docker 29.1.3 (EC2 i-07d731270e06161a3).
// Deploys the Flask guestbook app + PostgreSQL as Docker containers
// and runs Selenium UI tests against the deployed app container.

pipeline {
    agent any

    triggers {
        // Auto-trigger on every push to GitHub (webhook must be
        // configured on the repo: Payload URL = <jenkins>/github-webhook/).
        githubPush()
    }

    stages {
        stage('Lint') {
            steps {
                script {
                    // run flake8 but NEVER fail the shell step on its
                    // exit code: capture it ourselves instead, so the
                    // lint report is always archived below.
                    sh(script: '''
                        python3 -m pip install -q flake8 || pip install -q flake8
                        flake8 app/ > lint-report.txt 2>&1
                        echo $? > .flake8-exit
                    ''', returnStatus: true)
                    def lintExit = readFile('.flake8-exit').trim()
                    def lintReport = readFile('lint-report.txt')
                    archiveArtifacts artifacts: 'lint-report.txt',
                                     allowEmptyArchive: true
                    echo "flake8 exit code: ${lintExit}"
                    // Fail the build ONLY on syntax errors (E9xx).
                    // Style warnings (E501, W504, ...) are reported
                    // in lint-report.txt but do not block the pipeline.
                    if (lintReport =~ /E9\d\d/) {
                        error 'Lint failed: flake8 found syntax errors (E9xx). See lint-report.txt.'
                    }
                }
            }
        }

        stage('Build') {
            steps {
                // Install deps and byte-compile; both must succeed
                // before Deploy runs.
                sh 'python3 -m pip install -r app/requirements.txt'
                sh 'python3 -m compileall app/'
            }
        }

        stage('Deploy') {
            steps {
                sh '''
                    set -e
                    # One shared network for app, db and tests.
                    docker network inspect csc336net >/dev/null 2>&1 \
                        || docker network create csc336net

                    # Remove any previous deployment.
                    docker rm -f csc336-db csc336-app || true

                    # PostgreSQL 16.
                    docker run -d --name csc336-db --network csc336net \
                        -e POSTGRES_USER=guestbook \
                        -e POSTGRES_PASSWORD=guestbook \
                        -e POSTGRES_DB=guestbook \
                        postgres:16

                    # Wait until Postgres accepts connections.
                    for i in $(seq 1 30); do
                        if docker exec csc336-db pg_isready -U guestbook; then
                            break
                        fi
                        sleep 2
                    done

                    # Build and run the Flask app (port 5000).
                    docker build -t csc336-app app/
                    docker run -d --name csc336-app --network csc336net \
                        -p 5000:5000 \
                        -e DATABASE_URL=postgresql://guestbook:guestbook@csc336-db:5432/guestbook \
                        csc336-app

                    # Fail the stage if the app never answers.
                    curl --fail --retry 10 --retry-delay 5 \
                        --retry-all-errors http://localhost:5000
                '''
            }
        }

        stage('Test') {
            steps {
                sh '''
                    set -e
                    mkdir -p reports
                    docker build -t csc336-tests tests/
                    # Tests run INSIDE the csc336net network against the
                    # deployed app container (csc336-app:5000), not
                    # against localhost on the Jenkins host.
                    docker run --rm --network csc336net \
                        -v "$WORKSPACE/reports:/reports" \
                        -e APP_URL=http://csc336-app:5000 \
                        csc336-tests
                '''
                junit 'reports/report.xml'
                archiveArtifacts artifacts: 'reports/*.xml',
                                 allowEmptyArchive: true
            }
        }
    }

    post {
        always {
            // Email-ext plugin + SMTP are configured on the Jenkins
            // controller; this only defines the notification itself.
            // $BUILD_STATUS / $BUILD_NUMBER / $BUILD_URL are
            // email-ext token macros expanded by the plugin.
            emailext(
                to: 'zohaibtariq963@gmail.com',
                subject: 'CSC336 Pipeline #${BUILD_NUMBER} - ${BUILD_STATUS}',
                body: '''CSC336 DevOps Assignment 3 pipeline finished.

Build number: ${BUILD_NUMBER}
Status: ${BUILD_STATUS}
Build URL: ${BUILD_URL}

The Selenium JUnit report (reports/report.xml) is attached.
''',
                attachmentsPattern: 'reports/report.xml'
            )
        }
    }
}
