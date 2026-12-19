#!/usr/bin/env python3
import pathlib,secrets
p=pathlib.Path('.env')
if p.exists(): raise SystemExit('.env already exists; refusing overwrite')
s=pathlib.Path('.env.example').read_text().replace('REPLACE_WITH_RANDOM_32_CHAR_PASSWORD',secrets.token_hex(24)).replace('REPLACE_WITH_DIFFERENT_RANDOM_PASSWORD',secrets.token_hex(32)).replace('REPLACE_WITH_RANDOM_64_HEX_CHAR_VALUE',secrets.token_hex(32))
p.write_text(s);p.chmod(0o600)
print('Created private .env; default passkey authentication enabled.')
