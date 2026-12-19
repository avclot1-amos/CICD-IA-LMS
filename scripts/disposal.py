#!/usr/bin/env python3
"""Dry-run inventory only. Destruction is a separately authorised storage administration action."""
import pathlib,datetime,json,sys
root=pathlib.Path('backups');now=datetime.datetime.now().timestamp();days=30
items=[{'path':str(p),'age_days':round((now-p.stat().st_mtime)/86400,1)} for p in root.glob('*.enc') if now-p.stat().st_mtime>days*86400]
print(json.dumps({'dry_run':True,'proposed_retention_days':days,'candidates':items,'requires':['legal-hold check','risk-owner approval','independent custodian approval','provider-supported secure deletion and replica expiry evidence']},indent=2))
