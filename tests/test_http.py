"""Synthetic lab only. Negative requests must never be pointed at a live service."""
import os,re,urllib.parse
import requests,pytest
BASE=os.getenv('TEST_BASE','http://localhost:8080/Cn7000_lms')
assert urllib.parse.urlparse(BASE).hostname in {'localhost','127.0.0.1','app'}
PASSWORD=os.environ['SEED_PASSWORD']
def client(role):
    s=requests.Session();j=s.get(BASE+'/api.php?action=session',timeout=5).json();a,b=map(int,re.findall(r'\d+',j['captcha']))
    r=s.post(BASE+'/api.php?action=login',headers={'X-CSRF-Token':j['csrf']},json={'email':role+'@example.test','password':PASSWORD,'captcha':str(a+b)},timeout=5)
    assert r.status_code==200,r.text
    csrf=s.get(BASE+'/api.php?action=session',timeout=5).json()['csrf'];s.headers['X-CSRF-Token']=csrf
    return s
def post(s,action,body):return s.post(BASE+'/api.php?action='+action,json=body,timeout=5)
def test_headers_and_csrf():
    s=requests.Session();r=s.get(BASE+'/',timeout=5)
    assert "object-src 'none'" in r.headers['Content-Security-Policy'];assert r.headers['X-Content-Type-Options']=='nosniff'
    assert post(s,'login',{}).status_code==403
    s=client('learner');assert post(s,'quiz',{'answers':[]}).status_code==200
    s.headers['Origin']='https://attacker.invalid';assert post(s,'quiz',{'answers':[]}).status_code==403
def test_sql_injection_login():
    s=requests.Session();j=s.get(BASE+'/api.php?action=session',timeout=5).json();a,b=map(int,re.findall(r'\d+',j['captcha']))
    r=s.post(BASE+'/api.php?action=login',headers={'X-CSRF-Token':j['csrf']},json={'email':"' OR 1=1 --",'password':PASSWORD,'captcha':str(a+b)},timeout=5)
    assert r.status_code==401

def test_certificate_workflow_and_rbac():
    learner=client('learner');trainer=client('trainer');reg=client('registrar')
    rows=learner.get(BASE+'/api.php?action=dashboard',timeout=5).json()['enrolments'];assert len(rows)==1
    rid=rows[0]['id'];assert learner.get(BASE+'/api.php?action=audit',timeout=5).status_code==403
    assert post(learner,'certificate',{'id':rid}).status_code==403
    assert post(reg,'certificate',{'id':rid}).status_code==409
    assert post(learner,'quiz',{'answers':['b','a','c','b','a']}).json()['score']==100
    assert post(reg,'certificate',{'id':rid}).status_code==409
    assert post(trainer,'practical',{'id':rid,'attendance':True,'practical':True}).status_code==200
    assert post(reg,'certificate',{'id':rid}).status_code==200
    assert post(reg,'certificate',{'id':rid}).status_code==409
    assert post(learner,'finding',{'id':1,'status':'CLOSED','evidence':'forged'}).status_code==403

def test_capa_and_stored_xss_data():
    owner=client('risk_owner');aud=client('auditor');payload='<img src=x onerror=alert(1)>'
    assert post(aud,'finding',{'id':1,'status':'CLOSED','evidence':'skip'}).status_code==403
    assert post(owner,'finding',{'id':1,'status':'RETEST','evidence':payload}).status_code==200
    assert post(owner,'finding',{'id':1,'status':'CLOSED','evidence':'self close'}).status_code==403
    assert post(aud,'finding',{'id':1,'status':'CLOSED','evidence':'RT-001 independent permitted/prohibited test passed'}).status_code==200
    data=aud.get(BASE+'/api.php?action=dashboard',timeout=5).json();assert data['findings'][0]['action_evidence']==payload

def test_filesystem_http_boundaries():
    for path in ['.env','composer.json','database/schema.sql','src/bootstrap.php','backups/test.sql','.git/config']:
        r=requests.get(BASE+'/'+path,timeout=5);assert r.status_code in [403,404],(path,r.status_code)
    assert requests.get(BASE+'/api.php?action=health',timeout=5).json()['status']=='ok'

def test_z_brute_force_limit():
    s=requests.Session()
    for i in range(11):
        j=s.get(BASE+'/api.php?action=session',timeout=5).json();a,b=map(int,re.findall(r'\d+',j['captcha']))
        r=s.post(BASE+'/api.php?action=login',headers={'X-CSRF-Token':j['csrf']},json={'email':'missing@example.test','password':'wrong','captcha':str(a+b)},timeout=5)
    assert r.status_code==429
