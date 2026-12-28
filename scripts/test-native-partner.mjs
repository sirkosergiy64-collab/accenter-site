import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import vm from 'node:vm';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import worker from '../viz/worker.js';
const require=createRequire(import.meta.url);

const base=path.resolve(path.dirname(new URL(import.meta.url).pathname),'..');
class KV {
  data=new Map(); failNext=false;
  async get(k,t){const v=this.data.get(k);return v?(t==='json'?JSON.parse(v.value):v.value):null;}
  async put(k,value,opts={}){if(this.failNext&&k.startsWith('lead:p-')){this.failNext=false;throw Error('injected storage failure');}this.data.set(k,{value,metadata:opts.metadata});}
  async delete(k){this.data.delete(k);}
  async list({prefix,limit}){return {list_complete:true,keys:[...this.data.entries()].filter(([k])=>k.startsWith(prefix)).map(([name,v])=>({name,metadata:v.metadata})).sort((a,b)=>a.name.localeCompare(b.name)).slice(0,limit)};}
}
const VIZ=new KV(),env={VIZ,PARTNER_NATIVE_ENABLED:'1'};
const seed=async(code,role)=>VIZ.put('c:'+createHash('sha256').update(code).digest('hex'),JSON.stringify({role,n:'TEST'}));
await seed('TEST-MGR','mgr');await seed('TEST-PARTNER','partner');
const call=async(route,body,override={},headers={})=>{
 const req=new Request('https://fixture.invalid'+route,{method:'POST',headers:{Origin:'https://accenter.agency','Content-Type':'application/json','CF-Connecting-IP':'192.0.2.1',...headers},body:JSON.stringify(body)});
 const res=await worker.fetch(req,{...env,...override});return {status:res.status,data:await res.json()};
};
let captured=null;
const server=http.createServer(async(req,res)=>{
 const u=new URL(req.url,'http://localhost');
 res.setHeader('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; font-src 'self'; frame-src 'none'; form-action 'self'");
 if(u.pathname==='/__fixture/status'){const records=(await VIZ.list({prefix:'lead:p-',limit:1000})).keys;const leads=(await Promise.all(records.map(k=>VIZ.get(k.name,'json')))).map(x=>({kind:x.kind,source:x.attribution.source,marketingConsent:x.marketingConsent,id:x.id}));res.setHeader('Content-Type','application/json');return res.end(JSON.stringify({leads}));}
 if(u.pathname==='/__fixture/fail-next'&&req.method==='POST'){VIZ.failNext=true;res.writeHead(204);return res.end();}
 if(u.pathname==='/api/partner-lead'){
   let chunks=[];for await(const c of req)chunks.push(c);captured=JSON.parse(Buffer.concat(chunks).toString('utf8'));
   const result=await call('/partner-lead',captured);res.writeHead(result.status,{'Content-Type':'application/json'});return res.end(JSON.stringify(result.data));
 }
 if(u.pathname==='/assets/partner-native-config.json'){
   res.setHeader('Content-Type','application/json');return res.end(JSON.stringify({enabled:true,metaEnabled:false,pixelId:'1154436354025893',endpoint:'/api/partner-lead'}));
 }
 const known={
 '/designers/':'designers/index.html',
 '/assets/partner-native.mjs':'assets/partner-native.mjs',
 '/assets/partner-native.css':'assets/partner-native.css',
 '/assets/shell.css':'assets/shell.css',
 '/designers/accenter-gaid.pdf':'designers/accenter-gaid.pdf',
 '/designers/accenter-gaid.jpg':'designers/accenter-gaid.jpg'
 };
 if(known[u.pathname]&&fs.existsSync(path.join(base,known[u.pathname]))){
   const f=known[u.pathname],t=f.endsWith('.mjs')?'text/javascript':f.endsWith('.css')?'text/css':f.endsWith('.pdf')?'application/pdf':f.endsWith('.jpg')?'image/jpeg':'text/html';
   res.setHeader('Content-Type',t+';charset=utf-8');return res.end(fs.readFileSync(path.join(base,f)));
 }
 res.writeHead(404);res.end('');
});
async function verifyBackend(){
 const payload={requestId:crypto.randomUUID(),name:'TEST ONLY',phone:'+380000000000',city:'TEST CITY',role:'designer',email:'synthetic@example.invalid',studio:'TEST STUDIO',operationalConsent:true,marketingConsent:false,attribution:{source:'ig',medium:'paid_social',campaign:'accenter_designers',creative:'9876',adset:'1234',email:'synthetic@example.invalid'}};
 const disabled=await call('/partner-lead',payload,{PARTNER_NATIVE_ENABLED:'0'});assert.equal(disabled.status,503);
 const healthReq=new Request('https://fixture.invalid/partner-health',{headers:{Origin:'https://accenter.agency'}});
 assert.equal((await worker.fetch(healthReq,{...env,PARTNER_NATIVE_ENABLED:'0'})).status,503);
 assert.equal((await worker.fetch(healthReq,{...env,PARTNER_RATE_REQUIRED:'1'})).status,503);
 assert.equal((await worker.fetch(healthReq,{...env,PARTNER_RATE_REQUIRED:'1',PARTNER_RATE:{limit:async()=>({success:true})}})).status,200);
 const limited=await call('/partner-lead',payload,{PARTNER_RATE_REQUIRED:'1',PARTNER_RATE:{limit:async()=>({success:false})}});assert.equal(limited.status,429);
 const noConsent=await call('/partner-lead',{...payload,operationalConsent:false});assert.equal(noConsent.status,400);
 const noOrigin=await call('/partner-lead',payload,{}, {Origin:'https://invalid.example'});assert.equal(noOrigin.status,403);
 const honeypot=await call('/partner-lead',{...payload,hp:'bot'});assert.equal(honeypot.status,400);
 VIZ.failNext=true;const failed=await call('/partner-lead',payload);assert.equal(failed.status,503);assert.equal((await VIZ.list({prefix:'lead:p-',limit:1000})).keys.length,0);
 const valid=await call('/partner-lead',payload);assert.equal(valid.status,200);assert.equal(valid.data.committed,true);assert.equal(valid.data.kind,'designer');assert.equal(valid.data.marketingConsent,false);
 assert.equal('name' in valid.data,false);assert.equal('email' in valid.data,false);assert.equal('phone' in valid.data,false);
 const id=valid.data.id;assert.match(id,/^p-[0-9a-f]{24}$/);
 assert.equal((await VIZ.list({prefix:'lead:p-',limit:1000})).keys.length,1);
 const repeat=await call('/partner-lead',payload);assert.equal(repeat.data.id,id);assert.equal((await VIZ.list({prefix:'lead:p-',limit:1000})).keys.length,1);
 // corrected data under the same request UUID: a record of its own, the first one stays intact (28.12.2026; before that 409)
 {const fixed=await call('/partner-lead',{...payload,phone:'+380000000001'});assert.equal(fixed.status,200);assert.notEqual(fixed.data.id,id);
  const both=await Promise.all([id,fixed.data.id].map(k=>VIZ.get('lead:'+k,'json')));assert.deepEqual(both.map(x=>x.phone),[payload.phone,'+380000000001']);await VIZ.delete('lead:'+fixed.data.id);}
 const queue=await call('/leads',{code:'TEST-MGR'});assert.equal(queue.status,200);assert.equal(queue.data.leads.length,1);assert.equal(queue.data.leads[0].kind,'designer');assert.equal(queue.data.leads[0].fingerprint,undefined);
 assert.equal(queue.data.leads[0].attribution.source,'instagram');assert.equal(queue.data.leads[0].attribution.email,undefined);
 const restricted=await call('/leads',{code:'TEST-PARTNER'});assert.equal(restricted.data.leads.length,0);
 const illegalDone=await call('/leads',{code:'TEST-PARTNER',done:id,st:'done'});assert.equal(illegalDone.status,403);
 const officeHtml=fs.readFileSync(path.join(base,'office/index.html'),'utf8');
 const start=officeHtml.indexOf('async function confirmPartnerDone('),end=officeHtml.indexOf('function drawCrm()',start);
 const helperContext={};vm.createContext(helperContext);vm.runInContext(fs.readFileSync(path.join(base,'assets/partner-deal.js'),'utf8'),helperContext);
 const F={id:0,created:1,client:2,contact:3,channel:4,type:5,req:6,src:7,models:8,sum:9,pre:10,paid:11,left:12,status:13,next:14,date:15,who:16,ship:17,city:18,eta:19,note:20};
 const saves=[];const ctx={LEADS:queue.data.leads,W:32,F,window:{AccenterPartnerDeal:helperContext.AccenterPartnerDeal},ME:()=>({n:'TEST'}),T0:new Date(),toIso:x=>x,
  DB:{deals:{rows:[]}},S:{code:'TEST-MGR'},can:()=>true,byPhone:()=>'',office:async(route,data)=>{if(route==='boot')return {deals:{rows:ctx.DB.deals.rows.slice()}};assert.equal(route,'saveDeal');saves.push(data);const v=data.deal.v.slice();v[0]='CRM-TEST';return {deal:{v}};},
  worker:async(route,data)=>({j:(await call(route,data)).data}),drawLeads:()=>{},drawCrm:()=>{},openDeal:()=>{},alert:x=>{throw Error(x);},errText:e=>String(e)};
 vm.createContext(ctx);vm.runInContext(officeHtml.slice(start,end),ctx);await ctx.leadToDeal(id,{});
 assert.equal(saves.length,1);assert.equal(saves[0].deal.v[F.type],'Дизайнер / агенція');assert.equal(saves[0].deal.v[F.channel],'Instagram');assert.equal(saves[0].deal.v[F.city],'TEST CITY');assert.equal(saves[0].deal.v[F.status],'Нова заявка');
 assert.equal((await VIZ.get('lead:'+id,'json')).st,'done');
 await ctx.leadToDeal(id,{});assert.equal(saves.length,1);
 console.log('PASS backend: actual Worker route, fake KV only, failure/retry/no duplicate, UTM allowlist, explicit consent, role restrictions, actual office saveDeal mapping/confirmation; no production calls.');
}
async function verifyClientBinding(){
 // A minimal DOM fixture invokes the exact module submit callback; no external requests.
 const clientText=fs.readFileSync(path.join(base,'assets/partner-native.mjs'),'utf8');
 const values=new Map(Object.entries({name:'TEST UI',phone:'+380000000001',city:'TEST CITY',role:'studio',operationalConsent:'yes'}));
 class FD {get(k){return values.get(k)||null}getAll(k){return []}}
 let onSubmit,focused=false;const receiptNode={textContent:''},h3={focus(){focused=true}},form={hidden:false,elements:{phone:{focus(){}}},reportValidity:()=>true,addEventListener(n,f){assert.equal(n,'submit');onSubmit=f;}};
 const note={textContent:'',classList:{toggle(){}}},success={hidden:true,querySelector(s){return s==='h3'?h3:receiptNode}},button={disabled:false,textContent:'Отримати гайд та умови'};
 const root={querySelector:s=>({'#partner-native-form':form,'#partner-status':note,'#partner-success':success,'#partner-submit':button})[s]};
 const map=new Map(),sandbox={URLSearchParams,location:{search:'?utm_source=fb&utm_medium=paid_social&utm_campaign=accenter_designers&utm_content=42',hostname:'localhost'},FormData:FD,sessionStorage:{getItem:k=>map.get(k),setItem:(k,v)=>map.set(k,v),removeItem:k=>map.delete(k)},crypto,console};
 vm.createContext(sandbox);vm.runInContext(clientText.replace(/^export /gm,''),sandbox);
 let last; sandbox.initPartner(root,{config:async()=>({enabled:true,metaEnabled:false}),endpoint:async()=>'/fake',fetch:async(_u,o)=>{last=JSON.parse(o.body);const r=await call('/partner-lead',last);return {ok:r.status===200,status:r.status,json:async()=>r.data}}});
 await new Promise(r=>setImmediate(r));assert.equal(button.disabled,false);assert.equal(success.hidden,true);
 const prev=(await VIZ.list({prefix:'lead:p-',limit:1000})).keys.length;
 VIZ.failNext=true;await onSubmit({preventDefault(){}});assert.equal(success.hidden,true);assert.equal(form.hidden,false);assert.match(note.textContent,/Не вдалося/);
 await onSubmit({preventDefault(){}});assert.equal(success.hidden,false);assert.equal(form.hidden,true);assert.equal(focused,true);assert.match(receiptNode.textContent,/^p-[0-9a-f]{24}$/);
 assert.equal((await VIZ.list({prefix:'lead:p-',limit:1000})).keys.length,prev+1);assert.equal(last.marketingConsent,false);assert.equal(last.attribution.source,'facebook');
 console.log('PASS client binding: exact form-submit handler + Worker + KV, failed write keeps success hidden; valid retry reveals guide/terms, no duplicate or Meta.');
}
async function verifySecurity(){
 const origin='https://accenter.agency',other='https://invalid.example';
 for(const o of [origin,other]){
  const req=new Request('https://fixture.invalid/partner-lead',{method:'OPTIONS',headers:{Origin:o,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'}});
  const res=await worker.fetch(req,env);
  assert.ok(res.ok);assert.equal(res.headers.get('Access-Control-Allow-Origin'),origin);
  assert.ok(res.headers.get('Access-Control-Allow-Methods').includes('POST'));
  assert.ok(res.headers.get('Access-Control-Allow-Headers').toLowerCase().includes('content-type'));
  assert.equal(res.headers.get('Vary'),'Origin');
 }
 const payload={name:'TEST',phone:'+380000000000',city:'TEST',role:'designer',operationalConsent:true,marketingConsent:false};
 const fresh=new KV(),newBody=()=>({...payload,requestId:crypto.randomUUID()});
 const w=async(b,headers={})=>call('/partner-lead',b,{VIZ:fresh},headers);
 for(const b of [{...newBody(),phone:'123456789abc'},{...newBody(),email:'not-an-email'},{...newBody(),hp:'bot'},{...newBody(),operationalConsent:false}])
  assert.equal((await w(b)).status,400);
 assert.equal((await w(newBody(),{'CF-Connecting-IP':''})).status,400);
 assert.equal((await w({...newBody(),comment:'x'.repeat(9000)})).status,413);
 assert.equal((await fresh.list({prefix:'lead:p-',limit:1000})).keys.length,0);
 for(let n=0;n<6;n++)assert.equal((await w(newBody())).status,200);
 assert.equal((await w(newBody())).status,429);
 assert.equal((await fresh.list({prefix:'lead:p-',limit:1000})).keys.length,6);
 const helperContext={};vm.createContext(helperContext);vm.runInContext(fs.readFileSync(path.join(base,'assets/partner-deal.js'),'utf8'),helperContext);
 const v=helperContext.AccenterPartnerDeal.map({id:'p-000000000000000000000000',kind:'designer',name:'=2+2',city:'=4+4',phone:'+380000000000'});
 assert.equal(v.client,"'=2+2");assert.equal(v.city,"'=4+4");assert.equal(v.contact,"'+380000000000");
 console.log('PASS security: CORS preflight allowlist, invalid input/honeypot/missing IP, 8KiB limit, six-per-hour best-effort KV limit, spreadsheet formula escaping.');
}
if(process.argv.includes('--serve')){
 await new Promise((yes,no)=>server.listen(7419,'127.0.0.1',yes).on('error',no));
 console.log('Local staging only: http://127.0.0.1:7419/designers/?utm_source=ig&utm_medium=paid_social&utm_campaign=accenter_designers&utm_content=9876');
}else {
 await verifyBackend();
 await verifyClientBinding();
 await verifySecurity();
 if(!process.argv.includes('--browser'))process.exit(0);
 // Browser test starts with a fresh mock queue (only synthetic credentials remain).
 for(const k of [...VIZ.data.keys()])if(!k.startsWith('c:'))VIZ.data.delete(k);
 const {chromium}=require('playwright');
 const exe=process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE||chromium.executablePath();
 if(!fs.existsSync(exe))throw Error('Chromium executable unavailable: run --serve and use isolated browser or set PLAYWRIGHT_CHROMIUM_EXECUTABLE.');
 await new Promise((yes,no)=>server.listen(0,'127.0.0.1',yes).on('error',no));
 const url='http://127.0.0.1:'+server.address().port;
 const browser=await chromium.launch({headless:true,executablePath:exe,args:['--no-sandbox','--disable-dev-shm-usage']});
 const context=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 const page=await context.newPage();let external=[];
 await page.route('**/*',route=>{const u=route.request().url();if(u.startsWith(url+'/'))return route.continue();external.push(u);return route.abort();});
 try{
  await page.goto(url+'/designers/?utm_source=ig&utm_medium=paid_social&utm_campaign=accenter_designers&utm_content=9876&utm_term=1234');
  await page.getByRole('link',{name:'Отримати гайд та умови',exact:true}).first().click();
  await page.waitForFunction(()=>!document.querySelector('#partner-submit').disabled);
  assert.equal(await page.locator('#partner-success').isVisible(),false);
  assert.equal(await page.locator('#partner-fallback').isVisible(),false);
  assert.equal(await page.locator('a[href="/designers/accenter-gaid.pdf"]').isVisible(),false);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),true);
  await page.locator('input[name=name]').fill('TEST ONLY');
  await page.locator('input[name=phone]').fill('+380000000000');
  await page.locator('input[name=city]').fill('TEST CITY');
  await page.locator('select[name=role]').selectOption('designer');
  await page.locator('input[name=operationalConsent]').check();
  assert.equal(await page.locator('input[name=marketingConsent]').isChecked(),false);
  VIZ.failNext=true;
  await page.getByRole('button',{name:'Отримати гайд та умови'}).click();
  await page.waitForFunction(()=>document.querySelector('#partner-status').textContent.includes('Не вдалося'));
  assert.equal((await VIZ.list({prefix:'lead:p-',limit:1000})).keys.length,0);
  assert.equal(await page.locator('#partner-success').isVisible(),false);
  await page.getByRole('button',{name:'Отримати гайд та умови'}).click();
  await page.locator('#partner-success').waitFor({state:'visible'});
  assert.equal(await page.locator('#partner-native-form').isVisible(),false);
  assert.equal(await page.getByRole('link',{name:'Завантажити гайд (PDF)'}).getAttribute('href'),'/designers/accenter-gaid.pdf');
  if(fs.existsSync(path.join(base,'designers/accenter-gaid.pdf'))){const pdf=await page.request.get(url+'/designers/accenter-gaid.pdf');assert.equal(pdf.status(),200);assert.equal((await pdf.body()).subarray(0,4).toString(),'%PDF');console.log('PASS local existing guide PDF is reachable after receipt.');}
  assert.equal(await page.locator('#partner-success').getByText('Дві моделі партнерства').isVisible(),true);
  assert.equal((await VIZ.list({prefix:'lead:p-',limit:1000})).keys.length,1);
  assert.equal(captured.attribution.source,'instagram');assert.equal(captured.marketingConsent,false);
  assert.equal(external.some(u=>/connect.facebook.net|facebook.com\/tr/.test(u)),false);
  if(process.env.PARTNER_TEST_SCREENSHOT)await page.screenshot({path:process.env.PARTNER_TEST_SCREENSHOT,fullPage:false});
  console.log('PASS browser: 390px /designers/ CTA, native form, failed-save state, successful retry, guide/terms receipt, no Meta requests.');
 }finally{await browser.close();server.close();}
}
