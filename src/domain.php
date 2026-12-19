<?php
declare(strict_types=1);
function e(mixed $v): string { return htmlspecialchars((string)$v, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }
function certificateEligible(array $r): bool {
    return (int)$r['score'] >= 80 && (int)$r['attendance'] === 1 && (int)$r['practical'] === 1;
}
function validTransition(string $old, string $new, string $role, int $owner, int $actor, string $evidence): bool {
    if (trim($evidence) === '') return false;
    return ($old === 'OPEN' && $new === 'RETEST' && $role === 'risk_owner' && $owner === $actor)
        || ($old === 'RETEST' && $new === 'CLOSED' && $role === 'auditor' && $owner !== $actor);
}
function csrfValid(string $expected, mixed $given): bool {
    return is_string($given) && $expected !== '' && hash_equals($expected, $given);
}
function allowedRole(string $role, array $allowed): bool { return in_array($role, $allowed, true); }
function jsonBytes(string $data): string {
    $value=base64_decode($data,true);
    if ($value===false || strlen($value)>32768) throw new InvalidArgumentException('Invalid binary value');
    return $value;
}
