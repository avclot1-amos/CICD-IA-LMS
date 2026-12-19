#!/usr/bin/env python3
import hashlib,json,pathlib,subprocess,datetime,os
r=pathlib.Path('reports');r.mkdir(exist_ok=True)
files=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(r.rglob('*')) if p.is_file() and p.name!='manifest.json']
sha=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
(r/'manifest.json').write_text(json.dumps({'commit':sha,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'build_url':os.getenv('BUILD_URL','local'),'files':files,'note':'Digest manifest, not a signature or proof of completeness. Retain externally with CI result and approvals.'},indent=2))
