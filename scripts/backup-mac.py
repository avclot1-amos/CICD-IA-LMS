#!/usr/bin/env python3
import hashlib,hmac,pathlib,sys
mode,file,keyfile=sys.argv[1:];p=pathlib.Path(file)
# Domain-separated MAC key. Passphrase file must contain high-entropy random bytes.
key=hashlib.sha256(b'amos-backup-mac-v1\0'+pathlib.Path(keyfile).read_bytes()).digest()
mac=hmac.new(key,p.read_bytes(),hashlib.sha256).hexdigest();side=pathlib.Path(file+'.hmac')
if mode=='seal':side.write_text(mac+'\n')
elif mode=='verify':
    if not hmac.compare_digest(side.read_text().strip(),mac):raise SystemExit('Backup integrity FAILED; refusing restore')
else:raise SystemExit('seal or verify required')
