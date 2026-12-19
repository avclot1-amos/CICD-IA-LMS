import unittest,tempfile,pathlib,hashlib,json,tarfile,io,importlib.util,argparse,os
from unittest.mock import patch
MODULE=pathlib.Path(__file__).resolve().parents[2]/'deploy/host_release.py'
spec=importlib.util.spec_from_file_location('host_release',MODULE);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
A='a'*40;B='b'*40
class DeploymentTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.base=pathlib.Path(self.tmp.name);self.root=self.base/'private';self.pub=self.base/'public_html/Cn7000_lms';self.pub.parent.mkdir()
  host.init(self.root,self.pub,'lms_test')
  for n in ['config.php','db-backup.cnf']:(self.root/'shared'/n).write_text('test-only');(self.root/'shared'/n).chmod(0o600)
 def tearDown(self):self.tmp.cleanup()
 def archive(self,sha,extra=None):
  files={'release.json':json.dumps({'commit':sha}).encode(),'public/index.php':b'<?php echo "test";','src/bootstrap.php':b'<?php // unit fixture'}
  if extra:files.update(extra)
  manifest={k:hashlib.sha256(v).hexdigest() for k,v in files.items()};files['release-manifest.json']=json.dumps(manifest).encode()
  p=self.base/('artifact-'+os.urandom(4).hex()+'.tar.gz')
  with tarfile.open(p,'w:gz') as t:
   for n,v in files.items():m=tarfile.TarInfo(n);m.size=len(v);t.addfile(m,io.BytesIO(v))
  return p,host.digest(p)
 def stage(self,sha):
  a,d=self.archive(sha);return host.stage(self.root,a,d,sha)
 def test_safe_stage_and_permissions(self):
  dest=self.stage(A);host.verify_release(dest,A)
  self.assertEqual(dest.stat().st_mode&0o777,0o711)
  self.assertEqual((dest/'public/index.php').stat().st_mode&0o777,0o644)
  self.assertEqual((dest/'src/bootstrap.php').stat().st_mode&0o777,0o600)
  self.assertFalse(self.pub.exists())
 def test_transport_digest_rejected(self):
  p,d=self.archive(A)
  with self.assertRaises(RuntimeError):host.stage(self.root,p,'0'*64,A)
 def test_traversal_and_symlink_refused(self):
  for name,kind in [('../escape','file'),('/escape','file'),('public/link','symlink')]:
   p=self.base/'bad.tar.gz'
   with tarfile.open(p,'w:gz') as t:
    m=tarfile.TarInfo(name)
    if kind=='symlink':m.type=tarfile.SYMTYPE;m.linkname='/etc/passwd';t.addfile(m)
    else:m.size=1;t.addfile(m,io.BytesIO(b'x'))
   with self.assertRaises(RuntimeError):host.stage(self.root,p,host.digest(p),A)
  self.assertFalse((self.base/'escape').exists())
 def test_existing_public_directory_protected(self):
  self.pub.mkdir();(self.pub/'existing.php').write_text('existing app')
  with self.assertRaises(RuntimeError):host.marker(self.root)
  c,p=host.marker(self.root,True);self.assertTrue(c['first_cutover_required']);self.assertEqual((p/'existing.php').read_text(),'existing app')
 def test_tampered_and_extra_files_refused(self):
  dest=self.stage(A);(dest/'public/index.php').write_text('changed')
  with self.assertRaises(RuntimeError):host.verify_release(dest,A)
  dest=self.stage(B);(dest/'public/release-manifest.json').write_text('{}')
  with self.assertRaises(RuntimeError):host.verify_release(dest,B)
 def test_same_sha_different_build_refused(self):
  self.stage(A);p,d=self.archive(A,{'public/new.txt':b'changed build'})
  with self.assertRaises(RuntimeError):host.stage(self.root,p,d,A)
 def test_failed_health_rolls_back_pointer_without_database_restore(self):
  self.stage(A);host.switch(self.root,A);self.pub.symlink_to(self.root/'current/public');archive,digest=self.archive(B)
  args=argparse.Namespace(mode='deploy',root=str(self.root),sha=B,archive=str(archive),digest=digest)
  with patch.object(host.shutil,'which',return_value='/usr/bin/tool'),patch.object(host.subprocess,'run'),patch.object(host,'encrypted_backup',return_value='backup-receipt') as backup,patch.object(host,'smoke',side_effect=[RuntimeError('new unhealthy'),None]):
   with self.assertRaises(RuntimeError):host.run(args)
  self.assertEqual(os.readlink(self.root/'current'),'releases/'+A);backup.assert_called_once()
  logs=[p for p in (self.root/'logs').glob('*.json')];self.assertEqual(len(logs),1)
  receipt=json.loads(logs[0].read_text());self.assertFalse(receipt['data_restored']);self.assertEqual(receipt['rollback_health'],'pass')
 def test_plan_never_promotes_or_backs_up(self):
  self.pub.mkdir();archive,digest=self.archive(A)
  args=argparse.Namespace(mode='plan',root=str(self.root),sha=A,archive=str(archive),digest=digest)
  with patch.object(host.shutil,'which',return_value='/usr/bin/tool'),patch.object(host.subprocess,'run'),patch.object(host,'encrypted_backup') as backup:host.run(args)
  backup.assert_not_called();self.assertFalse((self.root/'current').exists());self.assertTrue(self.pub.is_dir() and not self.pub.is_symlink())
 def test_first_deploy_failure_removes_only_created_links(self):
  archive,digest=self.archive(A);args=argparse.Namespace(mode='deploy',root=str(self.root),sha=A,archive=str(archive),digest=digest)
  with patch.object(host.shutil,'which',return_value='/usr/bin/tool'),patch.object(host.subprocess,'run'),patch.object(host,'encrypted_backup',return_value='backup'),patch.object(host,'smoke',side_effect=RuntimeError('not healthy')):
   with self.assertRaises(RuntimeError):host.run(args)
  self.assertFalse(os.path.lexists(self.pub));self.assertFalse(os.path.lexists(self.root/'current'));self.assertTrue((self.root/'releases'/A).exists())
 def test_real_openssl_backup_readback_and_integrity_verifier(self):
  import subprocess,sys,shutil
  if not shutil.which('openssl'):self.skipTest('OpenSSL unavailable')
  tools=self.base/'bin';tools.mkdir();dump=tools/'mysqldump'
  dump.write_text("#!/bin/sh\nprintf 'CREATE TABLE synthetic_fixture(id INT);\\n'\n");dump.chmod(0o700)
  with patch.dict(os.environ,{'PATH':str(tools)+os.pathsep+os.environ['PATH']}):
   out=pathlib.Path(host.encrypted_backup(self.root,{'database':'lms_test'},None,'test-backup'))
  receipt=json.loads((out/'receipt.json').read_text());self.assertTrue(receipt['readback_verified']);self.assertFalse(receipt['restore_drill'])
  cmd=[sys.executable,str(MODULE.parent/'verify_backup.py'),str(out/'database.sql.enc'),'--key-file',str(self.root/'shared/backup.pass')]
  self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
  f=out/'database.sql.enc';f.write_bytes(f.read_bytes()+b'changed')
  self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
if __name__=='__main__':unittest.main()
