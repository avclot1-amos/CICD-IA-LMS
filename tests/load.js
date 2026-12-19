import http from 'k6/http';
import {check,sleep} from 'k6';
const base=__ENV.TARGET||'http://app/Cn7000_lms';
if(!/^http:\/\/(app|localhost|127\.0\.0\.1)(:\d+)?\/Cn7000_lms$/.test(base))throw new Error('Load tests are lab-only');
export const options={stages:__ENV.STRESS==='1'?[{duration:'30s',target:10},{duration:'30s',target:40},{duration:'30s',target:80},{duration:'30s',target:0}]:[{duration:'15s',target:5},{duration:'30s',target:5},{duration:'15s',target:0}],thresholds:{http_req_failed:['rate<0.01'],http_req_duration:['p(95)<1000'],checks:['rate>0.99']}};
export default function(){const r=http.get(base+'/api.php?action=health',{timeout:'5s'});check(r,{'HTTP 200':x=>x.status===200,'healthy':x=>x.json('status')==='ok'});sleep(1);}
