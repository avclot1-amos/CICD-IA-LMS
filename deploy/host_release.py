#!/usr/bin/env python3
"""Host-side code-only deployment. Requires Python 3.8+, PHP 8.3+, OpenSSL, mysqldump and SSH.
No database migration, seeding, live active scan or automatic data restoration occurs.
"""
import argparse,base64,datetime,fcntl,hashlib,hmac,json,os,pathlib,re,secrets,shutil,stat,subprocess,tarfile,tempfile,time,urllib.request
URL='https://quizquestapp.com/Cn7000_lms'
SHA=re.compile(r'^[a-f0-9]{40}$')
def require(ok,msg):
 if not ok:raise RuntimeError(msg)
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def private_file(path):
 require(path.is_file() and not path.is_symlink(),'Missing private file: '+path.name)
 require(path.stat().st_uid==os.getuid() and stat.S_IMODE(path.stat().st_mode)&0o077==0,'Private file must be owned by this user and mode 0600: '+path.name)
def marker(root,allow_unmanaged=False):
 require(root.is_absolute() and root.name not in {'','public_html'},'Invalid private root')
 require((root/'.amos-deploy-root').is_file(),'Host is not initialised')
 private_file(root/'shared/hosting.json');c=json.loads((root/'shared/hosting.json').read_text())
 pub=pathlib.Path(c['public_path']);require(pub.is_absolute() and pub.name=='Cn7000_lms' and pub.parent.name=='public_html','Unexpected public path')
 pub=pub.parent.resolve()/pub.name
 require(pub.parent.exists(),'Public parent must already exist')
 require(root!=pub.parent and pub.parent not in root.parents and root not in pub.parent.parents,'Private/public directories overlap')
 require(re.fullmatch('[A-Za-z0-9_]+',c['database']) is not None,'Invalid configured database name')
 require(c['url']==URL,'Unexpected configured target URL')
 expected=str(root/'current/public')
 managed=not os.path.lexists(pub) or (pub.is_symlink() and os.readlink(pub)==expected)
 require(managed or allow_unmanaged,'Existing Cn7000_lms is not managed by this deployer. Stop and complete the documented first-cutover backup/migration.')
 c['first_cutover_required']=not managed
 return c,pub
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None
def smoke(sha,root):
 opener=urllib.request.build_opener(NoRedirect);headers={'Cache-Control':'no-cache'}
 auth=root/'shared/smoke-basic.json'
 if auth.exists():
  private_file(auth);a=json.loads(auth.read_text());headers['Authorization']='Basic '+base64.b64encode((a['username']+':'+a['password']).encode()).decode()
 for attempt in range(6):
  try:
   req=urllib.request.Request(URL+'/api.php?action=health&deployment='+sha,headers=headers)
   with opener.open(req,timeout=8) as r:
    payload=json.load(r);require(r.status==200 and payload.get('status')=='ok' and payload.get('release_sha')==sha,'Unexpected live release health')
   for suffix in ['/', '/assets/style.css']:
    with opener.open(urllib.request.Request(URL+suffix,headers=headers),timeout=8) as r:require(r.status==200,'Smoke failed');r.read(512)
   return
  except Exception:
   if attempt==5:raise
   time.sleep(2)
def switch(root,sha):
 require(SHA.fullmatch(sha) is not None,'Invalid release SHA')
 temp=root/('current.next-'+secrets.token_hex(5));temp.symlink_to('releases/'+sha);os.replace(temp,root/'current')
def verify_release(release,sha):
 require(release.is_dir() and not release.is_symlink(),'Missing release directory')
 manifest=json.loads((release/'release-manifest.json').read_text());seen=set()
 for name,expected in manifest.items():
  p=pathlib.PurePosixPath(name);require(not p.is_absolute() and '..' not in p.parts,'Manifest path invalid')
  f=release/name;require(f.is_file() and not f.is_symlink() and digest(f)==expected,'Release content mismatch: '+name);seen.add(name)
 actual={str(f.relative_to(release)) for f in release.rglob('*') if f.is_file() and f.relative_to(release).as_posix()!='release-manifest.json'}
 require(actual==seen,'Unexpected release files')
 require(not any(f.is_symlink() for f in release.rglob('*')),'Symlink inside release')
 require(json.loads((release/'release.json').read_text())['commit']==sha,'Release metadata SHA mismatch')
def stage(root,archive,expected,sha):
 require(re.fullmatch('[a-f0-9]{64}',expected) is not None and digest(archive)==expected,'Transport digest mismatch')
 dest=root/'releases'/sha
 if dest.exists():
  verify_release(dest,sha)
  receipt=root/'logs'/('artifact-'+sha+'.sha256')
  require(receipt.is_file() and receipt.read_text().strip()==expected,'Same SHA has a different or unrecorded artifact; use a new reviewed commit')
  return dest
 work=pathlib.Path(tempfile.mkdtemp(prefix='.staging-',dir=root/'releases'))
 try:
  with tarfile.open(archive,'r:gz') as tar:
   members=tar.getmembers();require(len(members)<30000 and sum(x.size for x in members)<150*1024*1024,'Archive limit exceeded');names=set()
   for m in members:
    p=pathlib.PurePosixPath(m.name);require(not p.is_absolute() and '..' not in p.parts and p.parts and p.parts[0] in {'src','public','vendor','scripts','deploy','composer.json','composer.lock','release.json','release-manifest.json'},'Unexpected archive path')
    require(m.name not in names,'Duplicate archive path');names.add(m.name)
    require(m.isdir() or m.isfile(),'Archive links/special entries refused')
    f=work.joinpath(*p.parts)
    if m.isdir():f.mkdir(parents=True,exist_ok=True)
    else:
     f.parent.mkdir(parents=True,exist_ok=True)
     with tar.extractfile(m) as source,open(f,'xb') as out:shutil.copyfileobj(source,out)
  verify_release(work,sha)
  # Static Apache assets must be readable while secrets/code remain account-private.
  work.chmod(0o711)
  for f in work.rglob('*'):
   public=f.relative_to(work).parts[0]=='public'
   f.chmod((0o755 if public else 0o700) if f.is_dir() else (0o644 if public else 0o600))
  os.rename(work,dest);(root/'logs'/('artifact-'+sha+'.sha256')).write_text(expected+'\n');return dest
 except Exception:
  shutil.rmtree(work,ignore_errors=True);raise
def mac_file(path,key):
 derived=hashlib.sha256(b'amos-deploy-backup-mac-v1\0'+key.read_bytes()).digest();h=hmac.new(derived,digestmod=hashlib.sha256)
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 side=path.with_suffix(path.suffix+'.hmac');side.write_text(h.hexdigest()+'\n');side.chmod(0o600)
 return h.hexdigest()
def encrypted_backup(root,c,previous,run):
 key=root/'shared/backup.pass';cnf=root/'shared/db-backup.cnf'
 for p in [key,cnf,root/'shared/config.php']:private_file(p)
 out=root/'backups'/run;out.mkdir(mode=0o700)
 dump=out/'database.sql.enc';err=open(out/'backup-private.log','wb')
 args=['mysqldump','--defaults-extra-file='+str(cnf),'--single-transaction','--skip-lock-tables','--no-tablespaces','--hex-blob',c['database']]
 source=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=err)
 encoder=subprocess.Popen(['openssl','enc','-aes-256-cbc','-salt','-pbkdf2','-iter','200000','-pass','file:'+str(key),'-out',str(dump)],stdin=subprocess.PIPE,stderr=err)
 original=hashlib.sha256()
 try:
  for b in iter(lambda:source.stdout.read(1024*1024),b''):original.update(b);encoder.stdin.write(b)
  encoder.stdin.close();require(source.wait()==0 and encoder.wait()==0,'Database backup failed; inspect private backup log')
 finally:
  source.stdout.close()
  if source.poll() is None:source.kill();source.wait()
  if encoder.poll() is None:encoder.kill();encoder.wait()
  err.close()
 dump.chmod(0o600);db_mac=mac_file(dump,key)
 decoder=subprocess.Popen(['openssl','enc','-d','-aes-256-cbc','-pbkdf2','-iter','200000','-pass','file:'+str(key),'-in',str(dump)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
 restored=hashlib.sha256()
 for b in iter(lambda:decoder.stdout.read(1024*1024),b''):restored.update(b)
 decoder.stdout.close();require(decoder.wait()==0 and restored.digest()==original.digest(),'Backup decryption/readback failed')
 # Private settings and previous code; backup.pass deliberately excluded and kept separately.
 with tempfile.TemporaryDirectory(dir=out) as td:
  bundle=pathlib.Path(td)/'files.tar.gz'
  with tarfile.open(bundle,'w:gz') as tar:
   for name in ['hosting.json','config.php','db-backup.cnf']:tar.add(root/'shared'/name,arcname='shared/'+name,recursive=False)
   if previous:tar.add(root/'releases'/previous,arcname='release-'+previous,recursive=True)
  enc=out/'files.tar.gz.enc'
  subprocess.run(['openssl','enc','-aes-256-cbc','-salt','-pbkdf2','-iter','200000','-pass','file:'+str(key),'-in',str(bundle),'-out',str(enc)],check=True,stderr=subprocess.DEVNULL);enc.chmod(0o600);mac_file(enc,key)
 meta={'run':run,'previous_release':previous,'database_plaintext_sha256':original.hexdigest(),'database_ciphertext_sha256':digest(dump),'database_hmac':db_mac,'readback_verified':True,'restore_drill':False,'note':'Encrypted snapshot plus decryption/readback; not a full database restore test.'}
 (out/'receipt.json').write_text(json.dumps(meta,indent=2));return str(out)
def init(root,public,database):
 require(root.is_absolute() and public.is_absolute() and public.name=='Cn7000_lms' and public.parent.name=='public_html','Absolute intended paths required')
 require(re.fullmatch('[A-Za-z0-9_]+',database) is not None,'Database name required')
 require(root!=public.parent and public.parent not in root.parents and root not in public.parent.parents,'Private directory must be beside public_html, not within or above it')
 require(not root.exists() or not any(root.iterdir()),'Private root must be new or empty; existing configuration is not overwritten')
 root.mkdir(parents=True,exist_ok=True);root.chmod(0o711)
 for name in ['releases','shared','incoming','backups','logs']:(root/name).mkdir(exist_ok=True);(root/name).chmod(0o711 if name=='releases' else 0o700)
 (root/'.amos-deploy-root').write_text('amos-shared-host-v1\n');(root/'.amos-deploy-root').chmod(0o600)
 config={'url':URL,'public_path':str(public),'database':database};(root/'shared/hosting.json').write_text(json.dumps(config,indent=2));(root/'shared/hosting.json').chmod(0o600)
 (root/'shared/backup.pass').write_text(secrets.token_hex(48)+'\n');(root/'shared/backup.pass').chmod(0o600)
 print('Private deployment directories created. Live public directory was not changed. Install private config and backup account before plan/deploy.')
def run(a):
 os.umask(0o077);root=pathlib.Path(a.root).resolve()
 if a.mode=='init':init(root,pathlib.Path(a.public_path),a.database);return
 require(SHA.fullmatch(a.sha or '') is not None,'Full release SHA required')
 c,pub=marker(root,a.mode=='plan')
 with open(root/'deploy.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  for name in ['php','openssl','mysqldump']:require(shutil.which(name) is not None,'Missing host CLI tool: '+name)
  for name in ['config.php','db-backup.cnf','backup.pass']:private_file(root/'shared'/name)
  previous=None
  if (root/'current').is_symlink():
   link=os.readlink(root/'current');require(re.fullmatch(r'releases/[a-f0-9]{40}',link) is not None,'Unexpected current pointer');previous=link.split('/')[1]
  else:require(not os.path.lexists(root/'current'),'Unexpected current file')
  if previous:verify_release(root/'releases'/previous,previous)
  if a.mode=='rollback':release=root/'releases'/a.sha;verify_release(release,a.sha)
  else:release=stage(root,pathlib.Path(a.archive),a.digest,a.sha)
  subprocess.run(['php',str(release/'deploy/hosting-preflight.php'),str(release),str(root/'shared/config.php'),c['database'],str(root/'shared/db-backup.cnf')],check=True)
  if a.mode=='plan':print(json.dumps({'mode':'plan','sha':a.sha,'previous':previous,'target':URL,'promoted':False,'live_data_changed':False,'first_cutover_required':c['first_cutover_required']}));return
  if previous==a.sha:smoke(a.sha,root);print('Already active and healthy; no switch needed');return
  run_id=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+a.sha[:12]+'-'+secrets.token_hex(3)
  backup=encrypted_backup(root,c,previous,run_id);created=False;promoted=False
  receipt={'run':run_id,'mode':a.mode,'sha':a.sha,'previous':previous,'backup':backup,'target':URL}
  try:
   switch(root,a.sha);promoted=True
   if not os.path.lexists(pub):pub.symlink_to(root/'current/public');created=True
   smoke(a.sha,root);receipt['result']='deployed';print(json.dumps(receipt))
  except Exception:
   if promoted:
    if previous:switch(root,previous)
    else:
     if created and pub.is_symlink() and os.readlink(pub)==str(root/'current/public'):pub.unlink()
     if (root/'current').is_symlink():(root/'current').unlink()
   receipt['result']='failed-code-switch-reverted';receipt['data_restored']=False
   if previous:
    try:smoke(previous,root);receipt['rollback_health']='pass'
    except Exception:receipt['rollback_health']='failed: manual intervention required'
   raise
  finally:(root/'logs'/(run_id+'.json')).write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['init','plan','deploy','rollback']);p.add_argument('--root',required=True);p.add_argument('--sha');p.add_argument('--archive');p.add_argument('--digest');p.add_argument('--public-path');p.add_argument('--database');args=p.parse_args()
 try:run(args)
 except Exception as e:raise SystemExit('Deployment stopped: '+str(e))
