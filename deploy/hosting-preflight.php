<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli')exit(1);
$release=$argv[1]??'';$config=$argv[2]??'';$expectedDatabase=$argv[3]??'';$backupConfig=$argv[4]??'';
if(!is_file($config)||!is_dir($release))throw new RuntimeException('Missing release/config');
putenv('AMOS_PRIVATE_CONFIG='.$config);
require $release.'/src/bootstrap.php';
if(PHP_VERSION_ID<80300)throw new RuntimeException('PHP CLI 8.3+ required');
foreach(['pdo_mysql','openssl','mbstring','curl'] as $ext)if(!extension_loaded($ext))throw new RuntimeException('Required PHP extension unavailable');
foreach(['APP_ENV'=>'production','AUTH_MODE'=>'passkey','APP_ORIGIN'=>'https://quizquestapp.com','BASE_PATH'=>'/Cn7000_lms','RP_ID'=>'quizquestapp.com'] as $k=>$v)if(env($k)!==$v)throw new RuntimeException('Production configuration mismatch: '.$k);
if(strlen(env('AUDIT_KEY'))<32||env('TURNSTILE_SITE_KEY')===''||env('TURNSTILE_SECRET')==='')throw new RuntimeException('Production secrets/CAPTCHA not configured');
if(env('DB_NAME')!==$expectedDatabase)throw new RuntimeException('Backup/application database names differ');
$backup=parse_ini_file($backupConfig,true,INI_SCANNER_RAW);
if(($backup['client']['host']??'localhost')!==env('DB_HOST'))throw new RuntimeException('Backup/application database hosts differ');
foreach(['DB_PASSWORD','AUDIT_KEY','TURNSTILE_SITE_KEY','TURNSTILE_SECRET'] as $name)if(preg_match('/REPLACE|YOUR_/i',env($name)))throw new RuntimeException('Placeholder remains: '.$name);
$queries=[
 'SELECT id,email,password_hash,role,department,active,bootstrap_hash,bootstrap_expires FROM users LIMIT 0',
 'SELECT id,user_id,credential_id,public_key,counter FROM credentials LIMIT 0',
 'SELECT id,user_id,score,attendance,practical,assessor_id,certificate_by,certificate_at FROM enrolments LIMIT 0',
 'SELECT id,department,title,criterion,owner_id,status,action_evidence,retest_evidence,closed_by FROM findings LIMIT 0',
 'SELECT id,created_at,payload,mac FROM audit_events LIMIT 0',
 'SELECT bucket,window_id,hits FROM rate_limits LIMIT 0'];
foreach($queries as $q)sql($q);
if((int)sql('SELECT COUNT(*) FROM users WHERE active=1')->fetchColumn()===0)throw new RuntimeException('Provision users before deployment');
$meta=json_decode(file_get_contents($release.'/release.json'),true,16,JSON_THROW_ON_ERROR);
if(!preg_match('/^[a-f0-9]{40}$/',$meta['commit']??''))throw new RuntimeException('Invalid release metadata');
echo json_encode(['status'=>'pass','php'=>PHP_VERSION,'release_sha'=>$meta['commit'],'schema'=>'expected-columns-present','mode'=>'read-only']).PHP_EOL;
