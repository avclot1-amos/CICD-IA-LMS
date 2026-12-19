<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli')exit(1);
require dirname(__DIR__).'/src/bootstrap.php';
$email=$argv[1]??'';$role=$argv[2]??'';$department=$argv[3]??'';
if(!filter_var($email,FILTER_VALIDATE_EMAIL)||!in_array($role,['learner','trainer','registrar','risk_owner','auditor','manager'],true)||trim($department)==='')throw new RuntimeException('Usage: php create-hosted-user.php EMAIL ROLE DEPARTMENT; password on stdin');
$password=rtrim(stream_get_contents(STDIN),"\r\n");if(strlen($password)<16)throw new RuntimeException('Password must have at least 16 characters');
db()->beginTransaction();sql('INSERT INTO users(email,password_hash,role,department) VALUES(?,?,?,?)',[$email,password_hash($password,PASSWORD_DEFAULT),$role,$department]);$id=(int)db()->lastInsertId();
if($role==='learner')sql('INSERT INTO enrolments(user_id) VALUES(?)',[$id]);audit('hosted_account_created',['user_id'=>$id,'role'=>$role,'operator'=>'authorised CLI']);db()->commit();echo "Account created. Issue private enrolment token separately.\n";
