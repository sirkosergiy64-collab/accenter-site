// Server-side contract for a STAGING adapter only; never POST to production from tests.
// The actual Apps Script backend is not in this repo. Integrator must implement
// crm.writeOnce with transactional uniqueness (requestId) and read-after-write.
import {isId} from './client.mjs';
const SOURCES=new Set(['facebook','instagram','threads']);
const ROLE=new Set(['designer','studio','architecture']);
function sanitizeAttribution(input={}) {
  const a={}; if(SOURCES.has(input.source)) a.source=input.source;
  if(input.medium==='paid_social') a.medium=input.medium;
  if(/^(?:accenter_designers|[0-9]{1,30})$/.test(input.campaign||'')) a.campaign=input.campaign;
  for(const k of ['creative','adset']) if(/^[0-9]{1,30}$/.test(input[k]||'')) a[k]=input[k];
  return a;
}
export function makeHandler({crm,enabled=false}) {
 return async body=>{
  if(!enabled || !body) return {ok:false,error:'disabled'};
  const name=String(body.name||'').trim(),phone=String(body.phone||'').trim(),city=String(body.city||'').trim();
  if(!isId(body.requestId)||!name||name.length>80||phone.replace(/\D/g,'').length<9||
     phone.replace(/\D/g,'').length>15||!city||city.length>80||
     !ROLE.has(body.role)||body.operationalConsent!==true) return {ok:false,error:'validation'};
  try {
    const saved=await crm.writeOnce({
      requestId:body.requestId,kind:'designer',
      name,phone,city,role:body.role,
      operationalConsent:true,marketingConsent:body.marketingConsent===true,
      attribution:sanitizeAttribution(body.attribution)
    });
    // Must be actual persisted designer row, not general lead or Telegram delivery.
    if (!saved || saved.committed!==true || saved.kind!=='designer' ||
        saved.requestId!==body.requestId || !isId(saved.eventId)) return {ok:false,error:'unconfirmed'};
    return {ok:true,committed:true,requestId:saved.requestId,kind:'designer',
      eventId:saved.eventId,marketingConsent:saved.marketingConsent===true};
  } catch (_) {return {ok:false,error:'storage'};}
 };
}
