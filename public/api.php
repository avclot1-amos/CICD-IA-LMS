<?php
declare(strict_types=1);
require dirname(__DIR__).'/src/bootstrap.php';
require dirname(__DIR__).'/src/captcha.php';
$action=$_GET['action']??'';
if($_SERVER['REQUEST_METHOD']==='GET') {
    if($action==='health') {
        sql('SELECT id,role,active FROM users LIMIT 0');
        $metaFile=dirname(__DIR__).'/release.json';
        $meta=is_file($metaFile)?json_decode(file_get_contents($metaFile),true):[];
        reply(['status'=>'ok','simulation'=>true,'release_sha'=>$meta['commit']??'development']);
    }
    if($action==='session') {
        $a=random_int(1,9);$b=random_int(1,9);$_SESSION['captcha']=$a+$b;
        reply(['csrf'=>$_SESSION['csrf'],'signedIn'=>isset($_SESSION['uid']),'captcha'=>env('APP_ENV')==='lab'?"$a + $b":null,'siteKey'=>env('TURNSTILE_SITE_KEY'),'mode'=>env('AUTH_MODE','passkey')]);
    }
    $u=user();
    if($action==='dashboard') {
        $en=$u['role']==='learner'?sql('SELECT * FROM enrolments WHERE user_id=?',[$u['id']])->fetchAll():($u['role']==='risk_owner'?[]:sql('SELECT e.*,u.email FROM enrolments e JOIN users u ON u.id=e.user_id')->fetchAll());
        $find=$u['role']==='learner'?[]:($u['role']==='risk_owner'?sql('SELECT * FROM findings WHERE owner_id=?',[$u['id']])->fetchAll():sql('SELECT * FROM findings')->fetchAll());
        reply(['user'=>$u,'enrolments'=>$en,'findings'=>$find,'notice'=>'Synthetic training administration only; not an accredited BCLS/AED certificate.']);
    }
    if($action==='audit') {user(['auditor','manager']);reply(sql('SELECT * FROM audit_events ORDER BY id DESC LIMIT 200')->fetchAll());}
    fail(404,'Unknown endpoint');
}
if($_SERVER['REQUEST_METHOD']!=='POST') fail(405,'Method not allowed');
try {$p=json_decode(file_get_contents('php://input'),true,16,JSON_THROW_ON_ERROR);} catch(JsonException) {fail(400,'Invalid JSON');}
if(!is_array($p)) fail(400,'Invalid request');
if($action==='login') {
    $email=strtolower(trim((string)($p['email']??'')));
    rate('ip:'.($_SERVER['REMOTE_ADDR']??'unknown'),30);rate('account:'.$email,10);
    if(!captchaCheck((string)($p['captcha']??''))) fail(401,'Login could not be verified');
    $u=sql('SELECT * FROM users WHERE email=?',[$email])->fetch();
    $hash=$u['password_hash']??'$2y$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2uheWG/igi.';
    if(!password_verify((string)($p['password']??''),$hash) || !$u || !$u['active']) {audit('login_failed',['account_sha256'=>hash('sha256',$email)]);fail(401,'Login could not be verified');}
    session_regenerate_id(true);
    if(env('APP_ENV')==='lab' && env('AUTH_MODE')==='lab_password') { completeLogin((int)$u['id']);reply(['ok'=>true,'labBypass'=>true]); }
    $_SESSION['pending']=(int)$u['id'];$_SESSION['pending_exp']=time()+180;
    $count=(int)sql('SELECT COUNT(*) FROM credentials WHERE user_id=?',[$u['id']])->fetchColumn();
    reply(['ok'=>true,'passkey'=>$count?'verify':'enrol']);
}
if(str_starts_with($action,'key_')) {require dirname(__DIR__).'/src/passkeys.php';exit;}
$u=user();
if($action==='logout') {audit('logout');$_SESSION=[];session_destroy();reply(['ok'=>true]);}
if($action==='quiz') {
    user(['learner']);
    // Administrative learning check; no clinical assessment claims.
    $answers=$p['answers']??[];$score=0;foreach(['b','a','c','b','a'] as $i=>$correct) if(($answers[$i]??'')===$correct)$score+=20;
    db()->beginTransaction();sql('UPDATE enrolments SET score=? WHERE user_id=? AND certificate_at IS NULL',[$score,$u['id']]);audit('quiz_scored',['score'=>$score]);db()->commit();reply(['score'=>$score]);
}
if($action==='practical') {
    user(['trainer']);$id=(int)($p['id']??0);
    if(!is_bool($p['attendance']??null)||!is_bool($p['practical']??null))fail(422,'Boolean results required');
    db()->beginTransaction();$r=sql('SELECT * FROM enrolments WHERE id=? FOR UPDATE',[$id])->fetch();
    if(!$r || $r['user_id']==$u['id'] || $r['certificate_at']) {db()->rollBack();fail(409,'Assessment not available');}
    sql('UPDATE enrolments SET attendance=?,practical=?,assessor_id=? WHERE id=?',[(int)$p['attendance'],(int)$p['practical'],$u['id'],$id]);audit('practical_recorded',['enrolment'=>$id]);db()->commit();reply(['ok'=>true]);
}
if($action==='certificate') {
    user(['registrar']);$id=(int)($p['id']??0);db()->beginTransaction();
    $r=sql('SELECT * FROM enrolments WHERE id=? FOR UPDATE',[$id])->fetch();
    if(!$r || !certificateEligible($r) || $r['assessor_id']==$u['id'] || $r['user_id']==$u['id'] || $r['certificate_at']) {db()->rollBack();fail(409,'Certificate gate not met');}
    sql('UPDATE enrolments SET certificate_by=?,certificate_at=UTC_TIMESTAMP() WHERE id=?',[$u['id'],$id]);audit('synthetic_certificate_approved',['enrolment'=>$id]);db()->commit();reply(['ok'=>true]);
}
if($action==='finding') {
    $id=(int)($p['id']??0);$new=(string)($p['status']??'');$ev=trim((string)($p['evidence']??''));
    if(strlen($ev)>4000)fail(422,'Evidence too long');db()->beginTransaction();
    $r=sql('SELECT * FROM findings WHERE id=? FOR UPDATE',[$id])->fetch();
    if(!$r || !validTransition($r['status'],$new,$u['role'],(int)$r['owner_id'],(int)$u['id'],$ev)) {db()->rollBack();fail(403,'Transition requires independent authorised review and evidence');}
    if($new==='RETEST')sql('UPDATE findings SET status=?,action_evidence=? WHERE id=?',[$new,$ev,$id]);
    else sql('UPDATE findings SET status=?,retest_evidence=?,closed_by=? WHERE id=?',[$new,$ev,$u['id'],$id]);
    audit('finding_transition',['id'=>$id,'from'=>$r['status'],'to'=>$new]);db()->commit();reply(['ok'=>true]);
}
fail(404,'Unknown endpoint');
