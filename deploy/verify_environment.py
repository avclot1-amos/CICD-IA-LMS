#!/usr/bin/env python3
"""Fail closed if GitHub production environment lacks independent reviewers and protected-branch policy."""
import json,os,urllib.request
repo=os.environ['GITHUB_REPOSITORY'];token=os.environ['GH_TOKEN']
req=urllib.request.Request('https://api.github.com/repos/'+repo+'/environments/production',headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
with urllib.request.urlopen(req,timeout=15) as r:d=json.load(r)
rules=[r for r in d.get('protection_rules',[]) if r.get('type')=='required_reviewers']
if not any(r.get('reviewers') and r.get('prevent_self_review') is True for r in rules):raise SystemExit('Production requires configured reviewers with Prevent self-review. Plan/tier may not support this.')
if not (d.get('deployment_branch_policy') or {}).get('protected_branches'):raise SystemExit('Production must allow protected branches only. Protect main and keep this workflow main-only.')
print('Production reviewer and protected-branch policies verified')
