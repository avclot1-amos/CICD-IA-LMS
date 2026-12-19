// UNTRUSTED BUILD FOLDER: no deployment credentials, no Sonar token, no controller executors.
// Run fork/MR builds only on dedicated disposable agents without access to other jobs or networks.
pipeline {
  agent { label 'amos-disposable-lab' }
  options { timestamps(); disableConcurrentBuilds(); timeout(time:90,unit:'MINUTES'); buildDiscarder(logRotator(numToKeepStr:'30',artifactNumToKeepStr:'30')) }
  environment { COMPOSE_PROJECT_NAME="amosci${BUILD_NUMBER}"; IMAGE_TAG="ci${BUILD_NUMBER}" }
  stages {
    stage('Prepare') { steps { script { env.SEED_PASSWORD=java.util.UUID.randomUUID().toString(); env.BACKUP_KEY_FILE="${pwd(tmp:true)}/backup-key" }; sh 'umask 077; openssl rand -hex 48 > "$BACKUP_KEY_FILE"'; sh 'scripts/ci.sh preflight' } }
    stage('Lint, unit, filesystem') { steps { sh 'scripts/ci.sh unit' } }
    stage('Build and DB integration') { steps { sh 'scripts/ci.sh build' } }
    stage('Offline baseline defect demonstration') { steps { sh 'python3 scripts/mutation-demo.py' } }
    stage('Functional, regression, mobile UI') { steps { sh 'scripts/ci.sh functional' } }
    stage('FIDO2 MFA') { steps { sh 'scripts/ci.sh passkey' } }
    stage('SAST, SCA and container scan') { steps { sh 'scripts/ci.sh sast' } }
    stage('Isolated active ZAP') { steps { sh 'scripts/ci.sh dast' } }
    stage('Load') { steps { sh 'scripts/ci.sh load' } }
    stage('Stress') { steps { sh 'scripts/ci.sh stress' } }
    stage('Encrypted backup and restore') { steps { sh 'scripts/ci.sh restore' } }
  }
  post {
    always {
      sh 'scripts/ci.sh evidence'
      junit testResults:'reports/phpunit.xml,reports/http.xml,reports/ui.xml,reports/passkey.xml,reports/webauthn-protocol.xml',allowEmptyResults:true,skipPublishingChecks:true
      archiveArtifacts artifacts:'reports/**',allowEmptyArchive:true,fingerprint:true
      sh 'scripts/ci.sh cleanup'
      sh 'rm -f "$BACKUP_KEY_FILE"'
      deleteDir()
    }
  }
}
