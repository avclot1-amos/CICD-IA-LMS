<?php
declare(strict_types=1);require dirname(__DIR__).'/src/bootstrap.php';
if(env('APP_ENV')!=='lab')throw new RuntimeException('Seeding allowed only in lab');
if((int)sql('SELECT COUNT(*) FROM users')->fetchColumn()>0)throw new RuntimeException('Seed requires empty database');
$password=env('SEED_PASSWORD');if(strlen($password)<16)throw new RuntimeException('Supply SEED_PASSWORD of at least 16 characters');
$roles=['learner'=>'Training','trainer'=>'Training','registrar'=>'Administration','risk_owner'=>'IT','auditor'=>'Compliance','manager'=>'Management'];
foreach($roles as $role=>$dept){sql('INSERT INTO users(email,password_hash,role,department) VALUES(?,?,?,?)',[$role.'@example.test',password_hash($password,PASSWORD_DEFAULT),$role,$dept]);}
for($i=1;$i<=24;$i++){sql('INSERT INTO users(email,password_hash,role,department) VALUES(?,?,?,?)',[sprintf('learner%02d@example.test',$i),password_hash(bin2hex(random_bytes(32)),PASSWORD_DEFAULT),'learner','Training']);}
sql("INSERT INTO enrolments(user_id) SELECT id FROM users WHERE role='learner'");
$owner=(int)sql("SELECT id FROM users WHERE role='risk_owner'")->fetchColumn();
foreach([['IT','Restore evidence missing','A.8.13'],['HR','Leaver account review overdue','A.5.18'],['Training','Practical assessment record incomplete','A.5.33'],['Finance','Excessive reporting access','A.8.3'],['Procurement','Supplier security review incomplete','A.5.19'],['Development','Unreviewed change request','A.8.32'],['Facilities','Unattended terminal unlocked','A.7.7'],['Management','CAPA effectiveness not demonstrated','10.2']] as [$d,$t,$c])sql('INSERT INTO findings(department,title,criterion,owner_id,action_evidence,retest_evidence) VALUES(?,?,?,?,?,?)',[$d,$t,$c,$owner,'','']);
audit('synthetic_seed',['users'=>30,'findings'=>8]);echo "Created 30 synthetic users, 25 enrolments and 8 findings. No clinical data.\n";
