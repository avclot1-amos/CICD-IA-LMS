#!/usr/bin/env python3
"""Strict-host-key SSH transport. Secrets belong in the protected GitHub environment only."""
import argparse,os,pathlib,re,shlex,subprocess,tempfile,hashlib
p=argparse.ArgumentParser();p.add_argument('mode',choices=['plan','deploy','rollback']);p.add_argument('--sha',required=True);p.add_argument('--archive',default='dist/release.tar.gz');a=p.parse_args()
def need(k):
 v=os.environ.get(k,'')
 if not v:raise SystemExit('Missing deployment setting: '+k)
 return v
host=need('HOSTING_SSH_HOST');user=need('HOSTING_SSH_USER');port=need('HOSTING_SSH_PORT');root=need('HOSTING_PRIVATE_ROOT')
if not re.fullmatch(r'[A-Za-z0-9.-]+',host) or not re.fullmatch(r'[A-Za-z0-9_-]+',user):raise SystemExit('Invalid SSH endpoint')
if not port.isdigit() or not 1<=int(port)<=65535:raise SystemExit('Invalid SSH port')
if not re.fullmatch(r'/[A-Za-z0-9_./-]+',root) or '..' in pathlib.PurePosixPath(root).parts or root.endswith('/') or '/public_html' in root:raise SystemExit('Private root must be an absolute private path without spaces/traversal')
if not re.fullmatch('[a-f0-9]{40}',a.sha):raise SystemExit('Full commit SHA required')
with tempfile.TemporaryDirectory(prefix='amos-ssh-') as td:
 t=pathlib.Path(td);key=t/'key';known=t/'known_hosts';cfg=t/'config'
 key.write_text(need('HOSTING_SSH_KEY').strip()+'\n');key.chmod(0o600)
 known.write_text(need('HOSTING_KNOWN_HOSTS').strip()+'\n');known.chmod(0o600)
 cfg.write_text(f'Host amos-target\n HostName {host}\n User {user}\n Port {port}\n IdentityFile {key}\n UserKnownHostsFile {known}\n StrictHostKeyChecking yes\n IdentitiesOnly yes\n BatchMode yes\n ConnectTimeout 15\n ServerAliveInterval 15\n');cfg.chmod(0o600)
 def ssh(args):return subprocess.run(['ssh','-F',str(cfg),'amos-target',shlex.join(args)],check=True)
 # Host root must have been provisioned deliberately by the hosting administrator.
 ssh(['test','-f',root+'/.amos-deploy-root'])
 remote=root+'/incoming/host-release-'+a.sha+'.py'
 subprocess.run(['scp','-F',str(cfg),'deploy/host_release.py','amos-target:'+remote],check=True)
 cmd=['python3',remote,a.mode,'--root',root,'--sha',a.sha]
 if a.mode!='rollback':
  archive=pathlib.Path(a.archive);digest=hashlib.sha256(archive.read_bytes()).hexdigest()
  subprocess.run(['scp','-F',str(cfg),str(archive),'amos-target:'+root+'/incoming/'+a.sha+'.tar.gz'],check=True)
  cmd+=['--archive',root+'/incoming/'+a.sha+'.tar.gz','--digest',digest]
 ssh(cmd)
