// Native B2B partner intake. The Worker flag defaults off. No external API calls.
const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const SRC={fb:'facebook',ig:'instagram',th:'threads',facebook:'facebook',instagram:'instagram',threads:'threads'};
const ROLES={'designer':'Приватний дизайнер','studio':'Дизайн-студія','architect':'Архітектурне бюро','other':'Інше'};
const SEGMENTS={'mid':'Середній','premium':'Преміум','lux':'Люкс','unspecified':'Не визначено'};
const INTERESTS={'case':'Корпусні меблі','soft':'М’які меблі','table':'Столи','light':'Освітлення','decor':'Декор','terrace':'Терасні меблі'};
function val(s,max){return typeof s==='string'?s.replace(/[\u0000-\u001f<>]/g,' ').trim().slice(0,max):'';}
function attr(a={}) {
  const t={},src=String(a.source||'').toLowerCase();if(Object.hasOwn(SRC,src))t.source=SRC[src];
  if(a.medium==='paid_social')t.medium='paid_social';
  if(/^(?:accenter_designers|[0-9]{1,30})$/.test(a.campaign||''))t.campaign=a.campaign;
  for(const k of ['adset','creative']) if(/^[0-9]{1,30}$/.test(a[k]||''))t[k]=a[k];
  return t;
}
async function sha(s) {const b=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s));return Array.from(new Uint8Array(b),v=>v.toString(16).padStart(2,'0')).join('');}
export async function partnerIntake(body,req,env) {
  if(env.PARTNER_NATIVE_ENABLED!=='1')return {status:503,data:{error:'disabled'}};
  if(!body||!UUID.test(body.requestId||'')||body.hp)return {status:400,data:{error:'fields'}};
  const name=val(body.name,80),phone=val(body.phone,30),digits=phone.replace(/\D/g,''),city=val(body.city,80),role=String(body.role||''),email=val(body.email,120),studio=val(body.studio,80),portfolio=val(body.portfolio,180),comment=val(body.comment,300);
  if(!name||!city||digits.length<9||digits.length>15||!/^\+?[\d\s().-]+$/.test(phone)||!Object.hasOwn(ROLES,role)||body.operationalConsent!==true||
     (email&&!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)))return {status:400,data:{error:'fields'}};
  const segment=Object.hasOwn(SEGMENTS,body.segment)?SEGMENTS[body.segment]:'Не визначено';
  const interests=Array.isArray(body.interests)?[...new Set(body.interests)].filter(x=>Object.hasOwn(INTERESTS,x)).map(x=>INTERESTS[x]):[];
  const attribution=attr(body.attribution),marketingConsent=body.marketingConsent===true;
  const fields={kind:'designer',name,phone,city,role:ROLES[role],studio,email,portfolio,segment,interests,comment,attribution,operationalConsent:true,marketingConsent};
  const fingerprint=await sha(JSON.stringify(fields)); // internal comparison only, never sent to Meta or returned
  // Stable opaque key from the request UUID and its data. The same form always writes to one record; a corrected phone is other data,
  // so it gets its own record and can never overwrite (or be lost under) the first one, whatever region or moment it arrives in.
  const id='p-'+(await sha(body.requestId.toLowerCase()+'|'+fingerprint)).slice(0,24),key='lead:'+id;
  try {
    const old=await env.VIZ.get(key,'json');
    if(old) {
      if(old.kind!=='designer'||old.fingerprint!==fingerprint)return {status:409,data:{error:'conflict'}};
      return {status:200,data:{ok:true,committed:true,kind:'designer',id,requestId:body.requestId,eventId:id,marketingConsent:old.marketingConsent===true}};
    }
    // Best-effort KV rate limit; production also needs a configured abuse/rate control.
    const ip=req.headers.get('CF-Connecting-IP');if(!ip)return {status:400,data:{error:'client'}};
    const keyRate='partner-lr:'+(await sha(ip+'|'+new Date().toISOString().slice(0,13))).slice(0,24);
    const n=Number(await env.VIZ.get(keyRate)||0);if(n>=6)return {status:429,data:{error:'limit'}};
    const t=new Date().toISOString();
    const msg=[fields.role,studio,city,segment,interests.join(', '),comment].filter(Boolean).join(' · ').slice(0,600);
    const L={...fields,id,t,via:'Телефон',msg,items:[],tot:'',dm:'',page:'/designers/',fingerprint};
    // Upsert by request ID prevents an extra lead row even if a client retries. Telegram: worker.js, notify().
    await env.VIZ.put(key,JSON.stringify(L),{metadata:{t}});
    const confirmed=await env.VIZ.get(key,'json');
    if(!confirmed||confirmed.kind!=='designer'||confirmed.id!==id||confirmed.fingerprint!==fingerprint)
      return {status:503,data:{error:'pending'}};
    // Noncritical counters may race; authenticated CRM lists the actual stored leads.
    try {await env.VIZ.put(keyRate,String(n+1),{expirationTtl:7200});}catch(_){}
    try {const nn=Number(await env.VIZ.get('leadnew')||0);await env.VIZ.put('leadnew',String(nn+1));}catch(_){}
    // lead: лише для нового запису, щоб Worker один раз сповістив у Telegram (повторна спроба сюди не доходить).
    return {status:200,data:{ok:true,committed:true,kind:'designer',id,requestId:body.requestId,eventId:id,marketingConsent},lead:L};
  } catch(_) {return {status:503,data:{error:'storage'}};}
}
