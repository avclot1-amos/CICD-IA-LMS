#!/usr/bin/env python3
"""Package the exact tested image. No source rebuild or development dependencies during deployment."""
import argparse,hashlib,json,pathlib,re,shutil,subprocess,tarfile,tempfile,datetime
p=argparse.ArgumentParser();p.add_argument('--image',required=True);p.add_argument('--sha',required=True);p.add_argument('--output',default='dist');a=p.parse_args()
if not re.fullmatch('[a-f0-9]{40}',a.sha):raise SystemExit('Full commit SHA required')
out=pathlib.Path(a.output);out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='amos-package-') as td:
 root=pathlib.Path(td)/'release';root.mkdir()
 container=subprocess.check_output(['docker','create',a.image],text=True).strip()
 try:subprocess.run(['docker','cp',container+':/var/www/amos/.',str(root)],check=True)
 finally:subprocess.run(['docker','rm',container],check=True,stdout=subprocess.DEVNULL)
 shutil.rmtree(root/'tests',ignore_errors=True)
 # Only recognised application files cross the deployment boundary.
 for x in root.iterdir():
  if x.name not in {'src','public','vendor','scripts'}:raise SystemExit('Unexpected image path: '+x.name)
 for name in ['composer.json','composer.lock']:shutil.copy2(name,root/name)
 deploy=root/'deploy';deploy.mkdir();shutil.copy2('deploy/hosting-preflight.php',deploy/'hosting-preflight.php')
 (root/'release.json').write_text(json.dumps({'commit':a.sha,'built_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'target':'https://quizquestapp.com/Cn7000_lms/','database_migrations':False},indent=2)+'\n')
 files={}
 for x in sorted(root.rglob('*')):
  if x.is_symlink():raise SystemExit('Release symlink refused')
  if x.is_file():files[str(x.relative_to(root))]=hashlib.sha256(x.read_bytes()).hexdigest()
 (root/'release-manifest.json').write_text(json.dumps(files,sort_keys=True,indent=2)+'\n')
 archive=out/'release.tar.gz'
 with tarfile.open(archive,'w:gz') as tar:
  for x in sorted(root.rglob('*')):tar.add(x,arcname=str(x.relative_to(root)),recursive=False)
 (out/'release.tar.gz.sha256').write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  release.tar.gz\n')
 (out/'release-info.json').write_text((root/'release.json').read_text())
 print('Packaged tested image at '+a.sha)
