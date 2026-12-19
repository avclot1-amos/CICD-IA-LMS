#!/usr/bin/env python3
"""Verify encrypt-then-MAC BEFORE any approved restore/decryption. Does not perform restoration."""
import argparse,pathlib,hashlib,hmac
p=argparse.ArgumentParser();p.add_argument('backup');p.add_argument('--key-file',required=True);a=p.parse_args()
f=pathlib.Path(a.backup);key=pathlib.Path(a.key_file)
derived=hashlib.sha256(b'amos-deploy-backup-mac-v1\0'+key.read_bytes()).digest();mac=hmac.new(derived,digestmod=hashlib.sha256)
with f.open('rb') as stream:
 for chunk in iter(lambda:stream.read(1024*1024),b''):mac.update(chunk)
expected=f.with_suffix(f.suffix+'.hmac').read_text().strip()
if not hmac.compare_digest(mac.hexdigest(),expected):raise SystemExit('Integrity failed. Do not restore this backup.')
print('Backup HMAC verified. A restore still needs the approved isolated procedure.')
