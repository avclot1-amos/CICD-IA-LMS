#!/usr/bin/env python3
import json,sys
# Preserve raw k6 outputs from the baseline and subsequent run with their exact SHAs.
a,b=[json.load(open(p)) for p in sys.argv[1:3]]
def p95(x):
    metric=x['metrics']['http_req_duration'];return metric.get('values',metric)['p(95)']
old,new=p95(a),p95(b)
if old<=0:raise SystemExit('Invalid baseline')
result={'baseline_p95_ms':old,'current_p95_ms':new,'ratio':new/old,'accepted':new<=1000 and new/old<=1.2}
print(json.dumps(result,indent=2));sys.exit(0 if result['accepted'] else 1)
