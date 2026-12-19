<?php
declare(strict_types=1);require dirname(__DIR__).'/src/bootstrap.php';
function check(bool $ok,string $message): void {if(!$ok)throw new RuntimeException($message);}
check((int)sql('SELECT COUNT(*) FROM users')->fetchColumn()===30,'Synthetic seed population');
check((int)sql('SELECT COUNT(*) FROM enrolments')->fetchColumn()===25,'Enrolment relationship');
$before=(int)sql('SELECT score FROM enrolments WHERE id=1')->fetchColumn();db()->beginTransaction();sql('UPDATE enrolments SET score=17 WHERE id=1');db()->rollBack();check((int)sql('SELECT score FROM enrolments WHERE id=1')->fetchColumn()===$before,'Rollback');
foreach(['DELETE FROM audit_events WHERE id=-1','DROP TABLE nonexistent_table','CREATE TABLE forbidden_test(id INT)'] as $q){$denied=false;try{sql($q);}catch(PDOException){$denied=true;}check($denied,'App user excessive privileges: '.$q);}
foreach(sql('SELECT payload,mac FROM audit_events')->fetchAll() as $r)check(hash_equals($r['mac'],hash_hmac('sha256',$r['payload'],env('AUDIT_KEY'))),'Audit integrity');
echo "PASS DB counts, transaction rollback, denied DDL/delete and audit HMAC\n";
