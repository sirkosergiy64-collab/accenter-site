/**
 * STAGING ONLY. No production IDs/credentials. No UrlFetch/CAPI calls.
 * Installable trigger must be created separately on explicitly approved test FORM copy.
 * Default is disabled. Never run directly against production.
 */
const PARTNER_STAGE_HEADERS = [
  'ID','Дата заявки','Студія',"Ім'я",'Телефон','Email','Місто','Чим займається',
  'Сайт / Instagram','Проєктів на рік','Сегмент','Що цікавить','Звідки дізнались',
  'Етап','Чому відпав','Що вже зробили','Наступний крок','Дата кроку','ID угоди','Коментар'
];
const PARTNER_STAGE_OUTBOX = ['event_id','designer_id','event_time','source','campaign','adset','creative','consent','fbc','status'];
function pkNorm(s){return String(s||'').replace(/\s+/g,' ').trim();}
function pkOwn(a,k){return Object.prototype.hasOwnProperty.call(a,k);}
function pkCell(v){
  if(v instanceof Date)return v;
  v=Array.isArray(v)?v.join(', '):String(v==null?'':v).trim();
  // Stop spreadsheet-formula injection in names, phone, free text, and links.
  return /^[=+@\-\t\r]/.test(v)?"'"+v:v;
}
function pkReq(a,k){return pkNorm(a[k]);}
function pkMarketing(a){
  const v=a['Згода на рекламну аналітику Meta'];
  return Array.isArray(v) ? v.length===1&&v[0]==='Погоджуюсь' : v==='Погоджуюсь';
}
function pkSource(a){
  const a0=pkReq(a,'UTM source').toLowerCase(),raw=['fb','ig','facebook','instagram','threads','th'].includes(a0)?a0:'';
  return ({fb:'facebook',ig:'instagram',th:'threads'})[raw]||raw;
}
function pkAttr(a){
  const result={source:pkSource(a),campaign:'',adset:'',creative:''};
  const campaign=pkReq(a,'UTM campaign');if(/^(?:accenter_designers|[0-9]{1,30})$/.test(campaign))result.campaign=campaign;
  for(const pair of [['adset','UTM adset'],['creative','UTM creative']]){
    const val=pkReq(a,pair[1]);if(/^[0-9]{1,30}$/.test(val))result[pair[0]]=val;
  }
  return result;
}
function pkMap(a,designerId,submittedAt) {
  for(const k of ['Назва агенції або студії',"Ім'я та прізвище",'Телефон (Telegram, Viber або WhatsApp)','Email','Місто','Чим займається ваша компанія?','Скільки проектів на рік ви реалізуєте','Сегмент ваших клієнтів','Що вас цікавить','Згода на обробку персональних данних']){
    if(!pkOwn(a,k)||!pkReq(a,k)) throw new Error('Missing required answer: '+k);
  }
  const agree=a['Згода на обробку персональних данних'];
  if(!(Array.isArray(agree)?agree.includes('Погоджуюсь на обробку персональний даних'):agree==='Погоджуюсь на обробку персональний даних'))throw new Error('No operational consent');
  const givenSource=pkReq(a,'Як ви дізнались про Accenter'),attr=pkAttr(a);
  return [
    designerId,submittedAt,a['Назва агенції або студії'],a["Ім'я та прізвище"],a['Телефон (Telegram, Viber або WhatsApp)'],
    a.Email,a['Місто'],a['Чим займається ваша компанія?'],a['Сайт, Instagram або портфоліо']||'',
    a['Скільки проектів на рік ви реалізуєте'],a['Сегмент ваших клієнтів'],a['Що вас цікавить'],
    ({facebook:'Facebook',instagram:'Instagram',threads:'Threads'})[attr.source]||givenSource||'',
    'Нова заявка','','','Звʼязатися з клієнтом','','','STAGING: Form→CRM'
  ].map(pkCell);
}
function pkEvent(a,designerId,submittedAt){
  // Only consented and structurally valid browser click reference is eligible.
  // Never derive fake fbc with current time or treat UTMs as matching identifiers.
  const fbc=pkReq(a,'Meta click reference');
  if(!pkMarketing(a)||!/^fb\.1\.\d{13}\.[A-Za-z0-9_-]{8,300}$/.test(fbc))return null;
  const attr=pkAttr(a);
  return [designerId,designerId,Math.floor(submittedAt.getTime()/1000),attr.source,attr.campaign,attr.adset,attr.creative,true,fbc,'DISABLED_STAGING'];
}
function pkConfirmSheet(sh,expected) {
  if(!sh||sh.getLastColumn()<expected.length)return false;
  return sh.getRange(1,1,1,expected.length).getDisplayValues()[0].every((h,i)=>pkNorm(h)===expected[i]);
}
function pkFind(sh,id) {
  const last=sh.getLastRow();if(last<2)return 0;
  const matches=sh.getRange(2,1,last-1,1).getDisplayValues().map(r=>r[0]).reduce((out,val,i)=>val===id?out.concat(i+2):out,[]);
  if(matches.length>1)throw new Error('Duplicate stable ID; manual repair required');
  return matches[0]||0;
}
function pkWriteConfirmed(sheet, row, outbox, event, flush) {
  if(!pkConfirmSheet(sheet,PARTNER_STAGE_HEADERS))throw new Error('Designer schema mismatch');
  let n=pkFind(sheet,row[0]);
  if(!n){
    n=sheet.getLastRow()+1;
    sheet.getRange(n,1,1,row.length).setValues([row]);flush();
  }
  if(pkFind(sheet,row[0])!==n || sheet.getRange(n,1).getDisplayValue()!==row[0])throw new Error('Designer row not confirmed');
  if(event){
    if(!pkConfirmSheet(outbox,PARTNER_STAGE_OUTBOX))throw new Error('Staging outbox schema mismatch');
    if(!pkFind(outbox,event[0])) {
      outbox.getRange(outbox.getLastRow()+1,1,1,event.length).setValues([event]);flush();
      if(!pkFind(outbox,event[0]))throw new Error('Outbox not confirmed');
    }
  }
  return {committed:true,designerId:row[0],metaEligible:Boolean(event),metaTransmitted:false};
}
function pkResponseMap(response){
  const a={};response.getItemResponses().forEach(item=>{
    const k=pkNorm(item.getItem().getTitle());
    if(pkOwn(a,k))throw new Error('Ambiguous question title: '+k);
    a[k]=item.getResponse();
  });return a;
}
function partnerStagingOnFormSubmit(e){
  const p=PropertiesService.getScriptProperties();
  if(p.getProperty('PARTNER_STAGING_ENABLED')!=='1')return {committed:false,disabled:true};
  const fid=p.getProperty('PARTNER_STAGING_FORM_ID'),sid=p.getProperty('PARTNER_STAGING_CRM_ID');
  if(!e||!e.source||!e.response||!fid||!sid||e.source.getId()!==fid||
     !/^\[STAGING\]/.test(e.source.getTitle()))throw new Error('Not the configured STAGING form');
  const book=SpreadsheetApp.openById(sid);
  if(!/^\[STAGING\]/.test(book.getName()))throw new Error('Not a STAGING CRM spreadsheet');
  const responseId=e.response.getId();
  if(!responseId)throw new Error('Form response ID unavailable');
  const bytes=Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,fid+':'+responseId,Utilities.Charset.UTF_8);
  const designerId='DES-'+bytes.map(b=>(b&255).toString(16).padStart(2,'0')).join('').slice(0,32);
  const a=pkResponseMap(e.response),when=e.response.getTimestamp();
  const start=Date.parse(p.getProperty('PARTNER_STAGING_NOT_BEFORE')||'');
  if(!Number.isFinite(start)||!(when instanceof Date)||!Number.isFinite(when.getTime())||when.getTime()<start)return {committed:false,disabled:true,reason:'before_activation'};
  const row=pkMap(a,designerId,when),event=pkEvent(a,designerId,when);
  const lock=LockService.getScriptLock();lock.waitLock(20000);
  try {return pkWriteConfirmed(book.getSheetByName('Дизайнери'),row,book.getSheetByName('Partner Meta STAGING Outbox'),event,SpreadsheetApp.flush);}
  finally {lock.releaseLock();}
}
