/* First-party designer form. External tracking stays off until consent and explicit rollout. */
const SRC={fb:'facebook',ig:'instagram',th:'threads',facebook:'facebook',instagram:'instagram',threads:'threads'};
function readAttribution(search){
  const p=new URLSearchParams(search),a={},src=(p.get('utm_source')||'').toLowerCase();
  if(Object.hasOwn(SRC,src))a.source=SRC[src];
  if(p.get('utm_medium')==='paid_social')a.medium='paid_social';
  if(/^(?:accenter_designers|[0-9]{1,30})$/.test(p.get('utm_campaign')||''))a.campaign=p.get('utm_campaign');
  for(const [name,key] of [['utm_term','adset'],['utm_content','creative']]) if(/^[0-9]{1,30}$/.test(p.get(name)||''))a[key]=p.get(name);
  return a;
}
const eventId=/^p-[0-9a-f]{24}$/;
async function config(){
  const r=await fetch('/assets/partner-native-config.json',{cache:'no-store'});
  if(!r.ok)throw Error('config');return r.json();
}
async function endpoint(c){
  if(c.endpoint==='/api/partner-lead'&&['localhost','127.0.0.1'].includes(location.hostname))return c.endpoint;
  const r=await fetch('/ops/viz_url.txt',{cache:'no-store'}),u=(await r.text()).trim();
  if(!r.ok||!/^https:\/\/[\w.-]+\.workers\.dev$/.test(u))throw Error('endpoint');
  const check=await fetch(u+'/partner-health',{cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(5000)});if(!check.ok||(await check.json()).ready!==true)throw Error('health');
  return u+'/partner-lead';
}
const key='acPartnerRequest';
function getRequestId(){
  let id='';try{id=sessionStorage.getItem(key)||'';}catch(_){}
  if(!/^[0-9a-f-]{36}$/i.test(id)) {id=crypto.randomUUID();try{sessionStorage.setItem(key,id);}catch(_){}}
  return id;
}
async function maybeTrack(receipt,c,consent) {
  // Explicit consent from both current form and stored record.
  if(!consent||receipt.marketingConsent!==true||!eventId.test(receipt.eventId)||c.metaEnabled!==true)return;
  const pixelId=String(c.pixelId||'');if(!/^\d{8,24}$/.test(pixelId))return;
  // No hidden fallback, no automatic load if the visitor has not opted in.
  // Do not send query strings or form values to advertising; retain only the opaque event ID.
  const token='acPartnerSent:'+receipt.eventId;
  try {if(localStorage.getItem(token))return;localStorage.setItem(token,'1');}catch(_){return;}
  try{
    // Keep only an explicitly consented, format-checked Meta click identifier during the event.
    const fbclid=new URLSearchParams(location.search).get('fbclid')||'';
    const safeClick=/^[A-Za-z0-9_-]{10,300}$/.test(fbclid)?'?fbclid='+encodeURIComponent(fbclid):'';
    history.replaceState(null,'',location.pathname+safeClick);
    if(!window.fbq){
      const q=function(){q.callMethod?q.callMethod.apply(q,arguments):q.queue.push(arguments);};
      q.queue=[];q.push=q;q.loaded=true;q.version='2.0';window.fbq=q;window._fbq=q;
      const s=document.createElement('script');s.async=true;s.src='https://connect.facebook.net/en_US/fbevents.js';
      await new Promise((resolve,reject)=>{s.onload=resolve;s.onerror=reject;document.head.appendChild(s);});
    }
    fbq('set','autoConfig',false,pixelId);fbq('init',pixelId);
    fbq('trackSingle',pixelId,'Lead',{}, {eventID:receipt.eventId});
    history.replaceState(null,'',location.pathname);
  }catch(_){}
}
export function initPartner(root=document, options={}) {
  const fallback=root.querySelector('#partner-fallback');
  const form=root.querySelector('#partner-native-form'),note=root.querySelector('#partner-status'),success=root.querySelector('#partner-success'),button=root.querySelector('#partner-submit');
  if(!form||!note||!success||!button)return;
  const attribution=readAttribution(location.search);
  let requestId,ready=false,working=false,settings,api;
  const setNote=(s,error=false)=>{note.textContent=s;note.classList.toggle('pn-error',error);};
  button.disabled=true;setNote('Перевіряємо доступність анкети…');
  (async()=>{try{settings=await (options.config||config)();if(settings.enabled!==true)throw Error('disabled');
     api=await (options.endpoint||endpoint)(settings);requestId=getRequestId();ready=true;form.hidden=false;if(fallback)fallback.hidden=true;button.disabled=false;setNote('');
  }catch(_){form.hidden=true;if(fallback)fallback.hidden=false;setNote('Скористайтеся резервною анкетою або зателефонуйте нам.',true);}})();
  form.addEventListener('submit',async e=>{
    e.preventDefault();if(!ready||working||!form.reportValidity())return;
    const f=new FormData(form),phone=String(f.get('phone')||''),digits=phone.replace(/\D/g,'');
    if(digits.length<9||digits.length>15){setNote('Перевірте, будь ласка, номер телефону.',true);form.elements.phone.focus();return;}
    const consent=f.get('marketingConsent')==='yes';
    const body={requestId,name:String(f.get('name')||''),phone,city:String(f.get('city')||''),role:String(f.get('role')||''),studio:String(f.get('studio')||''),email:String(f.get('email')||''),portfolio:String(f.get('portfolio')||''),segment:String(f.get('segment')||''),interests:f.getAll('interests'),comment:String(f.get('comment')||''),hp:String(f.get('hp')||''),operationalConsent:f.get('operationalConsent')==='yes',marketingConsent:consent,attribution};
    if(!body.operationalConsent){setNote('Потрібна згода на обробку заявки.',true);return;}
    working=true;button.disabled=true;button.textContent='Надсилаємо…';setNote('');
    try{
      const send=()=>(options.fetch||fetch)(api,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),credentials:'omit',referrerPolicy:'no-referrer'});
      let res=await send();
      // Минула спроба збереглась, а людина виправила дані: надсилаємо виправлене новою анкетою, щоб воно не загубилось.
      if(res.status===409){try{sessionStorage.removeItem(key);}catch(_){}body.requestId=requestId=getRequestId();res=await send();}
      const receipt=await res.json();
      if(!res.ok||receipt.ok!==true||receipt.committed!==true||receipt.kind!=='designer'||receipt.requestId!==requestId||!eventId.test(receipt.eventId)||receipt.id!==receipt.eventId){
        if(res.status===409)throw Error('conflict');if(res.status===429)throw Error('limit');throw Error('pending');
      }
      // Only a verified server receipt can reveal the success content/CTA.
      form.hidden=true;if(typeof form.reset==='function')form.reset();if(typeof form.remove==='function')form.remove();success.hidden=false;setNote('');success.querySelector('[data-receipt]').textContent=receipt.id;
      success.querySelector('h3').focus();try{sessionStorage.removeItem(key);}catch(_){}
      const test=/^\s*(тест|test)(?![a-zа-яіїєґ])/i.test(body.name);
      try{if(window.gtag)window.gtag('event',test?'test_lead':'generate_lead',{lead_source:'designer_form',page_path:location.pathname});}catch(_){}
      try{if(!test&&window.awc)window.awc('partner');}catch(_){} // Google Ads: count only a confirmed receipt, no form data; ТЕСТ в імені — не конверсія
      if(!test)await maybeTrack(receipt,settings,consent);
    }catch(err){const msg=err.message==='conflict'?'Попередню спробу вже збережено з іншими даними. Зверніться до менеджера.':err.message==='limit'?'Забагато спроб. Спробуйте пізніше або зателефонуйте.':'Не вдалося підтвердити отримання заявки. Спробуйте ще раз: ми не створимо другу заявку за тією ж спробою.';
      setNote(msg,true);button.disabled=false;button.textContent='Отримати гайд та умови';
    } finally{working=false;}
  });
}
if(typeof document!=='undefined')initPartner();
