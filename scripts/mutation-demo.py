#!/usr/bin/env python3
"""Offline-only negative baseline; never modifies the real application or serves vulnerable code."""
import pathlib,tempfile,subprocess,json
source=pathlib.Path('src/domain.php').read_text()
mutation=source.replace(" && (int)$r['practical'] === 1",'')
assert mutation!=source
with tempfile.TemporaryDirectory(prefix='amos-mutation-') as d:
    p=pathlib.Path(d)/'domain.php';p.write_text(mutation)
    check=pathlib.Path(d)/'check.php'
    check.write_text('<?php require __DIR__."/domain.php"; exit(certificateEligible(["score"=>100,"attendance"=>1,"practical"=>0]) ? 1 : 0);')
    bad=subprocess.run(['php',str(check)],check=False).returncode
    p.write_text(source)
    good=subprocess.run(['php',str(check)],check=False).returncode
    result={'experiment':'offline omitted-practical mutation','baseline_detected':bad==1,'corrected_passed':good==0,'production_modified':False}
    pathlib.Path('reports').mkdir(exist_ok=True)
    pathlib.Path('reports/mutation.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result));raise SystemExit(0 if bad==1 and good==0 else 1)
