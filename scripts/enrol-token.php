<?php
declare(strict_types=1);require dirname(__DIR__).'/src/bootstrap.php';
$email=$argv[1]??'';$u=sql('SELECT id FROM users WHERE email=?',[$email])->fetch();if(!$u)throw new RuntimeException('Unknown user');
if((int)sql('SELECT COUNT(*) FROM credentials WHERE user_id=?',[$u['id']])->fetchColumn()>0)throw new RuntimeException('Existing passkey: use governed recovery, never silently reset');
$token=bin2hex(random_bytes(32));sql('UPDATE users SET bootstrap_hash=?,bootstrap_expires=DATE_ADD(UTC_TIMESTAMP(),INTERVAL 15 MINUTE) WHERE id=?',[hash('sha256',$token),$u['id']]);audit('enrolment_token_issued',['user_id'=>$u['id'],'operator'=>getenv('USER')?:'CLI']);echo "Private one-time token (15 minutes): ".$token."\n";
