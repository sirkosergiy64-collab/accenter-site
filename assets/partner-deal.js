/* Map native partner intake to existing CRM deal fields. No API calls. */
(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;else root.AccenterPartnerDeal=api;
})(typeof globalThis!=='undefined'?globalThis:this,function(){
  // Google Sheets text cells must not interpret user-provided strings as formulas.
  function sheetText(v){v=String(v||'');return /^[=+@\-\t\r]/.test(v)?"'"+v:v;}
  function map(L){
    if(!L||L.kind!=='designer'||!/^p-[0-9a-f]{24}$/.test(String(L.id||'')))return null;
    const a=L.attribution||{},channel=({facebook:'Facebook',instagram:'Instagram',threads:'Threads'})[a.source]||'Дизайнер';
    const details=[L.role,L.segment,L.interests?.join(', '),L.portfolio&&('Портфоліо: '+L.portfolio),L.comment].filter(Boolean).join(' · ');
    const tags=[a.source,a.medium,a.campaign,a.adset,a.creative].filter(Boolean).join(' / ');
    return {client:sheetText([L.studio,L.name].filter(Boolean).join(', ')),contact:sheetText([L.phone,L.email].filter(Boolean).join(', ')),
      channel,type:'Дизайнер / агенція',req:'Партнерська анкета: '+details,city:sheetText(L.city||''),status:'Нова заявка',
      note:'Заявка з партнерської анкети №'+L.id+(tags?' · UTM: '+tags:'')};
  }
  return {map};
});
