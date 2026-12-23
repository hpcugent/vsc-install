// Jenkinsfile: scripted Jenkins pipefile
// This file was automatically generated using 'python -m vsc.install.ci'
// DO NOT EDIT MANUALLY

pipeline {
agent any
stages {
    stage('checkout git') {
        steps {
            checkout scm
            // remove untracked files (*.pyc for example)
            sh 'git clean -fxd'
        }
    }
    stage('install uv') {
        steps {
            sh 'curl -L --silent https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-unknown-linux-gnu.tar.gz --output - | tar -xzv'
            sh 'cp uv-x86_64-unknown-linux-gnu/uv .'
            sh './uv --version'
            sh './uv python install 3.9'
            sh './uv sync --python 3.9 --managed-python'
            sh './uv sync --python 3.9 --managed-python --group dev'
        }
    }
    stage('install  ruff') {
        steps {
            sh 'curl -L --silent https://github.com/astral-sh/ruff/releases/download/0.15.1/ruff-x86_64-unknown-linux-gnu.tar.gz --output - | tar -xzv'
            sh 'cp ruff-x86_64-unknown-linux-gnu/ruff .'
            sh './ruff --version'
        }
    }
    stage('test pipeline') {
        parallel {
            stage ('ruff format') {
                steps {
                    sh './ruff format --check .'
                }
            }
            stage ('ruff check') {
                steps {
                    sh './ruff check .'
                }
            }
            stage('test') {
                steps {
                    sh './uv run tox'
                    sh 'rm -r $PWD/.venv $PWD/.tox'
                }
            }
        }
    }
    stage('coverage report') {
        steps {
            sh './uv run --active --managed-python coverage combine .coverage.regular'
            sh './uv run --active --managed-python coverage xml -o coverage.xml'
            // no --fail-under yet, set it once the combined baseline is known
            sh './uv run --active --managed-python coverage report'
        }
        post {
            always {
                recordCoverage(
                    tools: [[parser: 'COBERTURA', pattern: 'coverage.xml']],
                    sourceCodeRetention: 'LAST_BUILD'
                )
            }
        }
    }
}}
