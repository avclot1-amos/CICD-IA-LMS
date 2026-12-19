<?php
declare(strict_types=1);
require dirname(__DIR__).'/vendor/autoload.php';
// Hosting: configure environment at PHP-FPM or load a private configuration here, outside public_html.
$config=getenv('AMOS_PRIVATE_CONFIG');
// Hosted layout: <private>/releases/<SHA>/src, stable config at <private>/shared/config.php.
$hostingRoot=dirname(__DIR__,3);
if(!$config && is_file($hostingRoot.'/.amos-deploy-root'))$config=$hostingRoot.'/shared/config.php';
if ($config) { foreach (require $config as $k=>$v) putenv($k.'='.$v); }
function env(string $k, string $default=''): string { return getenv($k) === false ? $default : (string)getenv($k); }
function db(): PDO {
    static $pdo;
    if (!$pdo) $pdo=new PDO('mysql:host='.env('DB_HOST','db').';dbname='.env('DB_NAME','lms').';charset=utf8mb4',env('DB_USER'),env('DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_EMULATE_PREPARES=>false,PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC]);
    return $pdo;
}
function sql(string $q,array $args=[]): PDOStatement { $s=db()->prepare($q);$s->execute($args);return $s; }
function fail(int $status,string $message): never { http_response_code($status); header('Content-Type: application/json');echo json_encode(['error'=>$message]);exit; }
function reply(mixed $data): never { header('Content-Type: application/json');echo json_encode($data,JSON_THROW_ON_ERROR);exit; }
function audit(string $action,array $detail=[]): void {
    // HMAC detects row edits only while key is protected. External log export detects deletion/reordering.
    $payload=json_encode(['actor'=>$_SESSION['uid']??null,'action'=>$action,'detail'=>$detail,'time'=>gmdate('c'),'nonce'=>bin2hex(random_bytes(8))],JSON_THROW_ON_ERROR);
    $key=env('AUDIT_KEY'); if(strlen($key)<32) throw new RuntimeException('Audit key not configured');
    sql('INSERT INTO audit_events(payload,mac) VALUES(?,?)',[$payload,hash_hmac('sha256',$payload,$key)]);
}
function rate(string $bucket,int $max=10): void {
    $key=hash('sha256',$bucket);$window=intdiv(time(),900);
    sql('INSERT INTO rate_limits(bucket,window_id,hits) VALUES(?,?,1) ON DUPLICATE KEY UPDATE hits=hits+1',[$key,$window]);
    $n=(int)sql('SELECT hits FROM rate_limits WHERE bucket=? AND window_id=?',[$key,$window])->fetchColumn();
    if($n>$max) { header('Retry-After: 900');fail(429,'Please retry later'); }
}
function user(array $roles=[]): array {
    if(empty($_SESSION['uid']) || time()-($_SESSION['last']??0)>900 || time()-($_SESSION['started']??0)>28800) { unset($_SESSION['uid']);fail(401,'Sign in required'); }
    $u=sql('SELECT id,email,role,department,active FROM users WHERE id=?',[$_SESSION['uid']])->fetch();
    if(!$u || !$u['active']) fail(401,'Account unavailable');
    if($roles && !allowedRole($u['role'],$roles)) fail(403,'Not permitted');
    $_SESSION['last']=time();return $u;
}
function completeLogin(int $id): void {
    session_regenerate_id(true);$_SESSION=['uid'=>$id,'started'=>time(),'last'=>time(),'csrf'=>bin2hex(random_bytes(32))];audit('login_success');
}
if(PHP_SAPI!=='cli') {
    set_exception_handler(function(Throwable $ex): void { $id=bin2hex(random_bytes(8));error_log('AMOS error '.$id.' '.get_class($ex));fail(500,'Request failed; reference '.$id); });
    $prod=env('APP_ENV')==='production';
    if($prod && (env('AUTH_MODE')!=='passkey' || !str_starts_with(env('APP_ORIGIN'),'https://'))) fail(503,'Secure configuration required');
    ini_set('display_errors','0');ini_set('session.use_strict_mode','1');ini_set('session.use_only_cookies','1');
    session_name('AMOSSESSID');
    session_set_cookie_params(['lifetime'=>0,'path'=>env('BASE_PATH','/Cn7000_lms'),'secure'=>str_starts_with(env('APP_ORIGIN'),'https://'),'httponly'=>true,'samesite'=>'Strict']);if(!session_start())fail(503,'Session storage unavailable');
    $_SESSION['csrf']??=bin2hex(random_bytes(32));
    header("Content-Security-Policy: default-src 'self'; script-src 'self' https://challenges.cloudflare.com; frame-src https://challenges.cloudflare.com; connect-src 'self' https://challenges.cloudflare.com; style-src 'self'; img-src 'self' data:; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'self'");
    header('X-Content-Type-Options: nosniff');header('X-Frame-Options: DENY');header('Referrer-Policy: same-origin');header('Cross-Origin-Resource-Policy: same-origin');header('Cache-Control: no-store');
    header('Permissions-Policy: camera=(), microphone=(), geolocation=()');
    if($prod) header('Strict-Transport-Security: max-age=31536000');
    if((int)($_SERVER['CONTENT_LENGTH']??0)>65536) fail(413,'Request too large');
    if($_SERVER['REQUEST_METHOD']==='POST') {
        $origin=$_SERVER['HTTP_ORIGIN']??'';
        if($origin!=='' && $origin!==env('APP_ORIGIN')) fail(403,'Origin denied');
        if(!csrfValid($_SESSION['csrf'],$_SERVER['HTTP_X_CSRF_TOKEN']??$_POST['csrf']??null)) fail(403,'Invalid CSRF token');
    }
}
