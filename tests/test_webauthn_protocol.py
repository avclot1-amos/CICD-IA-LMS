"""Synthetic software authenticator: tests server verification, not physical browser/device security."""
import os,json,re,base64,hashlib,struct,subprocess
import requests
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes
BASE=os.getenv('TEST_BASE','http://localhost:8080/Cn7000_lms')
ORIGIN=os.getenv('TEST_ORIGIN','http://app')
RP=os.getenv('TEST_RP','app')
def b64(x):return base64.b64encode(x).decode()
def cbor(x):
    def head(major,n):
        if n<24:return bytes([major*32+n])
        if n<256:return bytes([major*32+24,n])
        return bytes([major*32+25])+struct.pack('>H',n)
    if isinstance(x,int):return head(0,x) if x>=0 else head(1,-1-x)
    if isinstance(x,bytes):return head(2,len(x))+x
    if isinstance(x,str):return head(3,len(x.encode()))+x.encode()
    if isinstance(x,dict):return head(5,len(x))+b''.join(cbor(k)+cbor(v) for k,v in x.items())
    raise ValueError('Unsupported test CBOR value')
def test_signed_passkey_and_negative_cases():
    token=os.getenv('TEST_ENROL_TOKEN')
    if not token:
        out=subprocess.check_output(['docker','compose','exec','-T','app','php','scripts/enrol-token.php','registrar@example.test'],text=True)
        token=out.strip().split()[-1]
    s=requests.Session()
    def session():
        j=s.get(BASE+'/api.php?action=session',timeout=5).json();s.headers['X-CSRF-Token']=j['csrf'];return j
    def post(action,data):return s.post(BASE+'/api.php?action='+action,json=data,timeout=5)
    def login():
        j=session();a,b=map(int,re.findall(r'\d+',j['captcha']))
        r=post('login',{'email':'registrar@example.test','password':os.environ['SEED_PASSWORD'],'captcha':str(a+b)})
        assert r.status_code==200,r.text
        assert s.get(BASE+'/api.php?action=dashboard',timeout=5).status_code==401
    def options():
        r=post('key_options',{'bootstrap':token});assert r.status_code==200,r.text;return r.json()['options']['publicKey']
    def client(kind,challenge,origin=ORIGIN):return json.dumps({'type':kind,'challenge':challenge,'origin':origin},separators=(',',':')).encode()
    login()
    assert post('key_options',{'bootstrap':'wrong'}).status_code==403
    key=ec.generate_private_key(ec.SECP256R1());pub=key.public_key().public_numbers();cid=os.urandom(32)
    cose=cbor({1:2,3:-7,-1:1,-2:pub.x.to_bytes(32,'big'),-3:pub.y.to_bytes(32,'big')})
    opt=options();cd=client('webauthn.create',opt['challenge'])
    auth=hashlib.sha256(RP.encode()).digest()+bytes([0x45])+struct.pack('>I',0)+bytes(16)+struct.pack('>H',len(cid))+cid+cose
    att=cbor({'fmt':'none','attStmt':{},'authData':auth})
    r=post('key_finish',{'clientDataJSON':b64(cd),'attestationObject':b64(att),'id':b64(cid)})
    assert r.status_code==200,r.text
    session();assert post('logout',{}).status_code==200
    def assertion(origin=ORIGIN,uv=True,corrupt=False,counter=1):
        login();opt=options();cd=client('webauthn.get',opt['challenge'],origin)
        ad=hashlib.sha256(RP.encode()).digest()+bytes([5 if uv else 1])+struct.pack('>I',counter)
        sig=key.sign(ad+hashlib.sha256(cd).digest(),ec.ECDSA(hashes.SHA256()))
        if corrupt:sig=sig[:-1]+bytes([sig[-1]^1])
        payload={'id':b64(cid),'clientDataJSON':b64(cd),'authenticatorData':b64(ad),'signature':b64(sig)}
        return post('key_finish',payload),payload
    for kwargs in [{'origin':'https://attacker.invalid'},{'uv':False},{'corrupt':True}]:
        r,_=assertion(**kwargs);assert r.status_code==401,r.text
    r,payload=assertion(counter=1);assert r.status_code==200,r.text
    session();assert post('logout',{}).status_code==200
    login();options()
    assert post('key_finish',payload).status_code==401  # old challenge cannot authenticate
