#!/usr/bin/env python3
"""Three GETs only, no crawler, scanner, authentication or mutation. TLS verification remains enabled."""
import sys,time,json,urllib.request,urllib.parse
base=sys.argv[1] if len(sys.argv)>1 else 'http://localhost:8080/Cn7000_lms'
u=urllib.parse.urlparse(base)
if u.hostname not in {'localhost','127.0.0.1','quizquestapp.com'} or u.path!='/Cn7000_lms' or u.query or u.fragment:raise SystemExit('Target not allowlisted')
if u.hostname=='quizquestapp.com' and u.scheme!='https':raise SystemExit('HTTPS required')
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
opener=urllib.request.build_opener(NoRedirect)
start=time.monotonic()
for path in ['/', '/assets/style.css','/api.php?action=health']:
    with opener.open(base+path,timeout=5) as r:
        body=r.read(100000)
        assert r.status==200
        if 'api.php' in path:assert json.loads(body)['status']=='ok'
        if path=='/':assert r.headers.get('X-Content-Type-Options')=='nosniff'
    time.sleep(1)
print(json.dumps({'status':'pass','method':'three read-only GETs','elapsed_seconds':round(time.monotonic()-start,2),'target':base}))
