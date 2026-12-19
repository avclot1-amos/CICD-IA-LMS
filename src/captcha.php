<?php
declare(strict_types=1);
function captchaCheck(string $answer): bool {
    if(env('APP_ENV')==='lab') {
        $correct=$_SESSION['captcha']??null;unset($_SESSION['captcha']);
        return $correct!==null && hash_equals((string)$correct,$answer);
    }
    if(env('TURNSTILE_SECRET')==='') return false;
    $c=curl_init('https://challenges.cloudflare.com/turnstile/v0/siteverify');
    curl_setopt_array($c,[CURLOPT_POST=>true,CURLOPT_POSTFIELDS=>http_build_query(['secret'=>env('TURNSTILE_SECRET'),'response'=>$answer]),CURLOPT_RETURNTRANSFER=>true,CURLOPT_TIMEOUT=>5]);
    $raw=curl_exec($c);$code=curl_getinfo($c,CURLINFO_HTTP_CODE);curl_close($c);
    $r=is_string($raw)?json_decode($raw,true):null;
    return $code===200 && ($r['success']??false)===true && ($r['hostname']??'')===parse_url(env('APP_ORIGIN'),PHP_URL_HOST) && ($r['action']??'')==='login';
}
