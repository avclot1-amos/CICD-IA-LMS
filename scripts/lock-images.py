#!/usr/bin/env python3
"""Resolve reviewable tags to immutable digests once. Commit resulting locks after vulnerability review."""
import json,subprocess,pathlib
p=pathlib.Path('security/images.lock.json')
if p.exists():raise SystemExit('Existing lock: update via a separate reviewed dependency branch')
result={}
for name,tag in json.load(open('security/images.json')).items():
    subprocess.run(['docker','pull',tag],check=True)
    info=json.loads(subprocess.check_output(['docker','image','inspect',tag]))[0]
    result[name]=info['RepoDigests'][0]
p.write_text(json.dumps(result,indent=2)+'\n')
pathlib.Path('compose.lock.yaml').write_text('services:\n  db:\n    image: '+result['mysql']+'\n  restoredb:\n    image: '+result['mysql']+'\n  selenium:\n    image: '+result['selenium']+'\n  app:\n    build:\n      args:\n        PHP_BASE: '+result['php']+'\n        COMPOSER_BASE: '+result['composer']+'\n')
print('Review scan results and commit security/images.lock.json + compose.lock.yaml')
