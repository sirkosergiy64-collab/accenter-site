// Staging-only client; not loaded by the live designer landing page.
export const CONFIG = Object.freeze({
  submissionEnabled: false,
  metaEnabled: false,
  pixelId: '1154436354025893'
});
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export const isId = v => typeof v === 'string' && UUID.test(v);
const SOURCE = new Set(['fb','ig','threads','facebook','instagram','th']);
const campaign = /^(?:accenter_designers|[0-9]{1,30})$/;
const number = /^[0-9]{1,30}$/;
export function attribution(search) {
  const p=new URLSearchParams(search), out={};
  const s=(p.get('utm_source')||'').toLowerCase();
  if(SOURCE.has(s)) out.source=s==='fb'?'facebook':s==='ig'?'instagram':s==='th'?'threads':s;
  if(p.get('utm_medium')==='paid_social') out.medium='paid_social';
  if(campaign.test(p.get('utm_campaign')||'')) out.campaign=p.get('utm_campaign');
  if(number.test(p.get('utm_content')||'')) out.creative=p.get('utm_content');
  if(number.test(p.get('utm_term')||'')) out.adset=p.get('utm_term');
  return out; // never arbitrary query strings, email, phone, URL or referrer
}
export function createFlow({config=CONFIG, submit, pixel, store, uuid, search=''}) {
  let inflight=false, requestId=null, finished=false;
  const locallySent=new Set();
  return async function register(fields) {
    if (!config.submissionEnabled) return {ok:false,reason:'disabled'};
    if (finished || inflight) return {ok:false,reason:'already_submitted'};
    if (fields.operationalConsent!==true) return {ok:false,reason:'consent_required'};
    requestId ||= uuid();
    if(!isId(requestId)) return {ok:false,reason:'bad_request_id'};
    inflight=true;
    try {
      const response=await submit({
        requestId,name:String(fields.name||'').trim(),phone:String(fields.phone||'').trim(),
        city:String(fields.city||'').trim(),role:String(fields.role||'').trim(),
        operationalConsent:true,marketingConsent:fields.marketingConsent===true,
        attribution:attribution(search)
      });
      // Do not trust 2xx, form clicks, redirects, honeypot success or generic {ok:true}.
      if (!response || response.ok!==true || response.committed!==true ||
          response.requestId!==requestId || response.kind!=='designer' || !isId(response.eventId)) {
        return {ok:false,reason:'not_confirmed'};
      }
      finished=true;
      if (config.metaEnabled===true && /^\d{8,24}$/.test(config.pixelId) &&
          fields.marketingConsent===true && response.marketingConsent===true) {
        const key='ac_partner_meta_lead:'+response.eventId;
        let seen=true;
        try { seen=Boolean(store.getItem(key)); } catch (_) {} // fail closed if no storage
        if (!seen && !locallySent.has(key)) {
          try {
            // Reserve before transmission: prefer a missed event over duplicate on retry.
            store.setItem(key,'1'); locallySent.add(key);
            await pixel(config.pixelId,response.eventId); // no PII / field values
          } catch (_) {} // CRM success remains success when ad blocker/storage/pixel fails
        }
      }
      return {ok:true};
    } catch (_) { return {ok:false,reason:'network'}; }
    finally { inflight=false; }
  };
}
// Optional actual Pixel adapter. It is NEVER called under default config.
// Before enabling, verify Meta automatic advanced matching is disabled for this dataset.
export async function sendPixel(pixelId,eventId,win=window,doc=document) {
  if (!win.fbq) {
    const q = function(){q.callMethod ? q.callMethod.apply(q,arguments) : q.queue.push(arguments);};
    q.queue=[]; q.push=q; q.loaded=true; q.version='2.0';
    win.fbq=q; win._fbq=q;
    const script=doc.createElement('script'); script.async=true;
    script.src='https://connect.facebook.net/en_US/fbevents.js';
    await new Promise((resolve,reject)=>{script.onload=resolve;script.onerror=reject;doc.head.appendChild(script);});
  }
  win.fbq('set','autoConfig',false,pixelId);
  win.fbq('init',pixelId);
  // Explicitly target this dataset only; no PageView or automatic user data.
  win.fbq('trackSingle',pixelId,'Lead',{}, {eventID:eventId});
}
export function bindForm(form,flow,setStatus) {
  form.addEventListener('submit',async e=>{
    e.preventDefault();
    const f=form.elements;
    const result=await flow({
      name:f.name.value,phone:f.phone.value,city:f.city.value,role:f.role.value,
      operationalConsent:f.operationalConsent.checked,
      marketingConsent:f.marketingConsent.checked
    });
    if(result.ok) {form.hidden=true;setStatus('Дякуємо. Заявку збережено.');}
    else if(result.reason!=='already_submitted') setStatus(result.reason==='disabled'?'Тестовий режим: надсилання вимкнено.':'Не вдалося підтвердити заявку. Спробуйте ще раз.');
  });
}
