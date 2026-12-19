<?php
declare(strict_types=1);
// Password authentication creates only a short-lived pending session, never an LMS session.
if(empty($_SESSION['pending']) || ($_SESSION['pending_exp']??0)<time()) fail(401,'Restart sign in');
rate('key:'.$_SESSION['pending'],20);
$uid=(int)$_SESSION['pending'];
$pending=sql('SELECT * FROM users WHERE id=? AND active=1',[$uid])->fetch();if(!$pending)fail(401,'Account unavailable');
$keys=sql('SELECT * FROM credentials WHERE user_id=?',[$uid])->fetchAll();
$wa=new \lbuchs\WebAuthn\WebAuthn('Amos synthetic LMS',env('RP_ID'),['none'],true);
if($action==='key_options') {
    $register=count($keys)===0;
    if($register) {
        $token=(string)($p['bootstrap']??'');
        if(!$pending['bootstrap_hash'] || strtotime($pending['bootstrap_expires'].' UTC')<time() || !hash_equals($pending['bootstrap_hash'],hash('sha256',$token)))fail(403,'Valid privately issued enrolment token required');
        $_SESSION['bootstrap_verified']=$pending['bootstrap_hash'];
        $args=$wa->getCreateArgs(hash('sha256','amos-user-'.$uid,true),$pending['email'],$pending['email'],60,true,true);
    } else $args=$wa->getGetArgs(array_column($keys,'credential_id'),60,true,true,true,true,true,true);
    $_SESSION['key_challenge']=base64_encode($wa->getChallenge()->getBinaryString());$_SESSION['key_exp']=time()+90;$_SESSION['key_register']=$register;
    reply(['register'=>$register,'options'=>$args]);
}
if($action!=='key_finish')fail(404,'Unknown passkey operation');
$challenge=$_SESSION['key_challenge']??'';$expires=$_SESSION['key_exp']??0;$register=$_SESSION['key_register']??false;
unset($_SESSION['key_challenge'],$_SESSION['key_exp'],$_SESSION['key_register']);
if($challenge==='' || $expires<time())fail(401,'Challenge expired or already used');
try {
    $client=jsonBytes((string)($p['clientDataJSON']??''));$cd=json_decode($client,true,16,JSON_THROW_ON_ERROR);
    if(($cd['origin']??'')!==env('APP_ORIGIN') || ($cd['crossOrigin']??false))throw new RuntimeException('Origin');
    db()->beginTransaction();
    // Serialise registration and signature-counter updates for this account.
    $locked=sql('SELECT * FROM users WHERE id=? FOR UPDATE',[$uid])->fetch();
    if($register) {
        if((int)sql('SELECT COUNT(*) FROM credentials WHERE user_id=?',[$uid])->fetchColumn()!==0 || !hash_equals((string)$locked['bootstrap_hash'],(string)($_SESSION['bootstrap_verified']??'')) || strtotime($locked['bootstrap_expires'].' UTC')<time())throw new RuntimeException('Enrolment unavailable');
        $data=$wa->processCreate($client,jsonBytes((string)($p['attestationObject']??'')),jsonBytes($challenge),true,true);
        sql('INSERT INTO credentials(user_id,credential_id,public_key,counter) VALUES(?,?,?,?)',[$uid,$data->credentialId,$data->credentialPublicKey,$data->signatureCounter??0]);
        sql('UPDATE users SET bootstrap_hash=NULL,bootstrap_expires=NULL WHERE id=?',[$uid]);
    } else {
        $id=jsonBytes((string)($p['id']??''));$key=sql('SELECT * FROM credentials WHERE user_id=? AND credential_id=?',[$uid,$id])->fetch();
        if(!$key)throw new RuntimeException('Credential unavailable');
        $wa->processGet($client,jsonBytes((string)($p['authenticatorData']??'')),jsonBytes((string)($p['signature']??'')),$key['public_key'],jsonBytes($challenge),(int)$key['counter'],true,true);
        sql('UPDATE credentials SET counter=? WHERE id=?',[$wa->getSignatureCounter()??0,$key['id']]);
    }
    audit($register?'passkey_enrolled':'passkey_verified',['user_id'=>$uid]);db()->commit();
} catch(Throwable $ex) {
    if(db()->inTransaction())db()->rollBack();audit('passkey_rejected',['user_id'=>$uid]);fail(401,'Passkey verification failed; restart sign in');
}
completeLogin($uid);reply(['ok'=>true]);
