// Integration test against Cloudflare's local workerd + KV emulator. No remote bindings or credentials.
import assert from 'node:assert/strict';
import {createHash,randomUUID} from 'node:crypto';
import {Miniflare} from 'miniflare';
const sha=s=>createHash('sha256').update(s).digest('hex');
const mf=new Miniflare({
  modules:[
    {type:'ESModule',path:'viz/worker.js'},
    {type:'ESModule',path:'viz/partner-native.mjs'}
  ],
  // Test emulator package supports dates through 2026-08-06 only; production config is untouched.
  compatibilityDate:'2026-08-06',
  bindings:{PARTNER_NATIVE_ENABLED:'1'},
  kvNamespaces:['VIZ'],
  kvPersist:false
});
try {
  await mf.ready;
  const kv=await mf.getKVNamespace('VIZ');
  // Synthetic test-only identities; no use/import of real production configuration.
  for(const [code,role] of [['TEST-MGR','mgr'],['TEST-PARTNER','partner']]){
    await kv.put('c:'+sha(code),JSON.stringify({role,n:'TEST'}));
  }
  const call=async(route,payload)=> {
    const r=await mf.dispatchFetch('http://fixture.invalid'+route,{
      method:'POST',
      headers:{Origin:'https://accenter.agency','Content-Type':'application/json','CF-Connecting-IP':'192.0.2.1'},
      body:JSON.stringify(payload)
    });
    return {status:r.status,headers:r.headers,data:await r.json()};
  };
  const payload={
    requestId:randomUUID(),name:'TEST MINIFLARE',phone:'+380000000000',city:'TEST',role:'designer',
    operationalConsent:true,marketingConsent:false,
    attribution:{source:'ig',medium:'paid_social',campaign:'accenter_designers',creative:'100'}
  };
  const invalid=await call('/partner-lead',{...payload,operationalConsent:false});
  assert.equal(invalid.status,400);
  assert.equal((await kv.list({prefix:'lead:p-'})).keys.length,0);
  const result=await call('/partner-lead',payload);
  assert.equal(result.status,200);
  assert.equal(result.headers.get('Access-Control-Allow-Origin'),'https://accenter.agency');
  assert.equal(result.data.committed,true);assert.equal(result.data.kind,'designer');
  assert.equal(result.data.marketingConsent,false);
  const id=result.data.id;
  assert.match(id,/^p-[0-9a-f]{24}$/);
  assert.deepEqual((await kv.list({prefix:'lead:p-'})).keys.map(k=>k.name),['lead:'+id]);
  const stored=await kv.get('lead:'+id,'json');
  assert.equal(stored.name,'TEST MINIFLARE');
  assert.equal(stored.kind,'designer');assert.equal(stored.attribution.source,'instagram');
  const repeat=await call('/partner-lead',payload);
  assert.equal(repeat.status,200);assert.equal(repeat.data.id,id);
  assert.equal((await kv.list({prefix:'lead:p-'})).keys.length,1);
  const denied=await call('/leads',{code:'INVALID'});
  assert.equal(denied.status,403);
  const lead=await call('/leads',{code:'TEST-MGR'});
  assert.equal(lead.status,200);assert.equal(lead.data.leads.length,1);
  assert.equal(lead.data.leads[0].kind,'designer');
  const noAccess=await call('/leads',{code:'TEST-PARTNER'});
  assert.equal(noAccess.data.leads.length,0);
  const done=await call('/leads',{code:'TEST-MGR',done:id,st:'done'});
  assert.equal(done.data.leads[0].st,'done');
  assert.equal((await kv.get('lead:'+id,'json')).st,'done');
  console.log('PASS Miniflare workerd + local KV: exact Worker modules, validation/receipt, real local KV storage+metadata, idempotent retry, manager-only lead read, marked done. No Cloudflare account, remote storage, CRM or Meta calls.');
}finally {await mf.dispose();}
