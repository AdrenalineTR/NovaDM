"use strict";
if(typeof importScripts==="function")importScripts("lang.js","common.js");
const {api,call,httpURL,resolveMedia,VIDEO,BITRATES,sourceFormats,AUDIO}=Nova;
const HOST_NAME="com.novadm.bridge";
const menus=api.contextMenus||api.menus;
function pairParts(code){
 const m=String(code||"").trim().match(/^NDM1:([0-9]{1,5}):([A-Za-z0-9_-]{43})$/);
 if(!m||+m[1]<1||+m[1]>65535)throw Error("NovaDM Tarayıcı uzantıları ekranındaki eşleştirme kodunu gir.");
 return {port:+m[1],key:m[2]};
}
async function storage(){return await call(api.storage.local.get,api.storage.local,null)||{}}
async function settings(){const s=await storage();return {overlay:s.overlay!==false,blockedHosts:Array.isArray(s.blockedHosts)?s.blockedHosts:[]};}
async function localRequest(path,body,pair){
 pair=pair||pairParts((await storage()).pairCode);
 const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),12000);
 try{
  const res=await fetch("http://127.0.0.1:"+pair.port+"/extension/v1/"+path,{method:body===undefined?"GET":"POST",headers:{"Content-Type":"application/json","X-Nova-Extension-Key":pair.key},body:body===undefined?undefined:JSON.stringify(body),signal:ctl.signal,cache:"no-store",credentials:"omit",redirect:"error"});
  let out=await res.json(); if(!res.ok||!out.ok){let e=Error(out.error||"NovaDM isteği reddetti.");e.httpStatus=res.status;throw e;}
  return out;
 }catch(e){if(e.name==="AbortError"||e instanceof TypeError){let err=Error("NovaDM'ye ulaşılamadı.");err.connection=true;throw err}throw e}
 finally{clearTimeout(timer)}
}
function cleanJob(j){
 if(!j||!["file","media"].includes(j.kind)||!httpURL(j.url))throw Error("İndirilebilir bir HTTP(S) bağlantısı bulunamadı.");
 const cleaned={kind:j.kind,url:httpURL(j.url),force:j.force===true};
 if(j.kind==="file")return cleaned;
 if(j.mode==="video"){
  if(!VIDEO.some(([v])=>v===String(j.quality)))throw Error("Video üst sınırı 2160p.");
  return {...cleaned,mode:"video",quality:String(j.quality),audio_format:"mp3"};
 }
 const fmt=String(j.audio_format);
 if(j.mode!=="audio"||!AUDIO.some(([a])=>a===fmt))throw Error("Geçersiz ses biçimi.");
 const q=sourceFormats.has(fmt)?"source":String(j.quality);
 if(!sourceFormats.has(fmt)&&!BITRATES.some(([b])=>b===q))throw Error("Ses hedefi en fazla 320 kbps.");
 return {...cleaned,mode:"audio",quality:q,audio_format:fmt};
}
async function nativeConnect(){
 if(!api.runtime.sendNativeMessage)throw Error("Tarayıcı yerel bağlantıyı desteklemiyor.");
 let r=await call(api.runtime.sendNativeMessage,api.runtime,HOST_NAME,{action:"connect"});
 if(!r?.ok)throw Error(r?.error||"Yerel bağlantı kurulamadı.");
 let pair=pairParts(r.code);
 await call(api.storage.local.set,api.storage.local,{pairCode:r.code});
 return {ok:true,version:r.version,media_ready:!!r.media_ready};
}
function compatible(v){const n=String(v||"0.0.0").split(".").map(Number);return n[0]>0||n[1]>=3}
async function ensureConnection(){
 try{
   const s=await localRequest("status");
   if(!compatible(s.version))throw Error("Eski NovaDM sürümü açık. 0.3.0 sürümünü çalıştır.");
   return s;
 }catch(e){
   if(e.message.startsWith("Eski NovaDM"))throw e;
   try{return await nativeConnect()}
   catch(err){let failure=Error("NovaDM otomatik açılamadı. Yeni NovaDMBridge bağlantısını kur veya uygulamayı aç. "+err.message);failure.canOpen=true;throw failure}
 }
}
async function enqueue(j){
 await ensureConnection();
 return await localRequest("enqueue",cleanJob(j))
}
const tabKey=id=>"lastJob_"+id;
const pageKey=url=>String(url||"").split("#")[0];
async function remember(tabId,page,result){
 if(!Number.isInteger(tabId)||!result?.id)return;
 await call(api.storage.local.set,api.storage.local,{[tabKey(tabId)]:{id:result.id,page:pageKey(page)},lastNovaJob:result.id});
}
async function latest(tabId,page,own){
 if(!Number.isInteger(tabId))return {ok:true,job:null};
 const saved=await storage(), x=saved[tabKey(tabId)];
 const id=x?.page===pageKey(page)?x?.id:null;
 for(const candidate of new Set([id,own?saved.lastNovaJob:null])){
   if(candidate)try{return {ok:true,job:await localRequest("job",{id:candidate}),other:candidate!==id}}catch{}
 }
 return {ok:true,job:null}
}
async function badgeProgress(tabId,j){
 if(!Number.isInteger(tabId)||!j)return;
 try{
   const action=api.action||api.browserAction;
   if(!action)return;
   let s=j.status==="Duraklatıldı"?"Ⅱ":j.indeterminate?"…":j.status==="Tamamlandı"?"100":j.status==="Hata"?"!":j.status==="Kuyrukta"?"…":String(Math.floor(j.progress||0))+"%";
   await call(action.setBadgeText,action,{tabId,text:s});
   await call(action.setBadgeBackgroundColor,action,{tabId,color:j.status==="Hata"?"#c14f50":"#21876a"});
   await call(action.setTitle,action,{tabId,title:"NovaDM · "+(globalThis.NovaLang?NovaLang.t(j.status):j.status)+" · "+Math.floor(j.progress||0)+"%"});
 }catch{}
}
async function updateBadge(tabId,ok,message){
 try{
  const action=api.action||api.browserAction;
  if(action&&Number.isInteger(tabId)){
   await call(action.setBadgeText,action,{tabId,text:ok?"OK":"!"});
   await call(action.setBadgeBackgroundColor,action,{tabId,color:ok?"#21876a":"#c14f50"});
   await call(action.setTitle,action,{tabId,title:message});
  }
  if(Number.isInteger(tabId)) await call(api.tabs.sendMessage,api.tabs,tabId,{type:"notice",text:message,ok});
 }catch{}
}
function menuCreate(options){try{if(globalThis.NovaLang)options.title=NovaLang.t(options.title);menus.create(options,()=>{void api.runtime.lastError})}catch{}}
function setupMenus(){
 try{menus.removeAll(()=>{
   void api.runtime.lastError;
   menuCreate({id:"nova-link",title:"NovaDM ile indir",contexts:["link"]});
   menuCreate({id:"nova-media",title:"NovaDM · Video / ses indir",contexts:["video","audio","page"]});
   for(const [q,label] of VIDEO)menuCreate({id:"video-"+q,parentId:"nova-media",title:"MP4 · "+label,contexts:["video","audio","page"]});
   menuCreate({id:"audio-original",parentId:"nova-media",title:"Original ses",contexts:["video","audio","page"]});
   for(const [fmt,label] of AUDIO.filter(([x])=>x!=="original")){
    if(sourceFormats.has(fmt))menuCreate({id:"audio-"+fmt,parentId:"nova-media",title:label,contexts:["video","audio","page"]});
    else menuCreate({id:"audio-"+fmt,parentId:"nova-media",title:label+" · 320 kbps",contexts:["video","audio","page"]});
   }
 })}catch{}
}
api.runtime.onInstalled.addListener(setupMenus);
if(api.runtime.onStartup)api.runtime.onStartup.addListener(setupMenus);
menus.onClicked.addListener(async(info,tab)=>{
 const id=String(info.menuItemId),url=id==="nova-link"?httpURL(info.linkUrl):resolveMedia(info.frameUrl||info.pageUrl||tab?.url,info.srcUrl);
 let j=id==="nova-link"?{kind:"file",url}:id.startsWith("video-")?{kind:"media",url,mode:"video",quality:id.slice(6),audio_format:"mp3"}:id.startsWith("audio-")?{kind:"media",url,mode:"audio",audio_format:id.slice(6),quality:sourceFormats.has(id.slice(6))?"source":"320"}:null;
 if(!j)return;
 try{let result=await enqueue(j);await remember(tab?.id,tab?.url||info.pageUrl,result);await badgeProgress(tab?.id,result);
  if(Number.isInteger(tab?.id))await call(api.tabs.sendMessage,api.tabs,tab.id,{type:"job-started",job:result});
 }
 catch(e){await updateBadge(tab?.id,false,e.message);}
});
api.runtime.onMessage.addListener((req,sender,respond)=>{
 if(!req||typeof req.type!=="string")return false;
 // Settings, pairing and direct popup actions may only come from extension pages.
 const own=typeof sender.url==="string"&&sender.url.startsWith(api.runtime.getURL(""));
 (async()=>{
  if(req.type==="overlay-settings")return {ok:true,...await settings()};
  if(req.type==="enqueue"){
    if(!own&&!sender.tab)throw Error("Geçersiz kaynak.");
    let result=await enqueue(req.job);
    let tabId=sender.tab?.id??(own?req.tabId:null),page=sender.tab?.url||(!own?sender.url:"")||req.page||req.job.url;
    await remember(tabId,page,result);await badgeProgress(tabId,result);
    if(own&&Number.isInteger(tabId))try{await call(api.tabs.sendMessage,api.tabs,tabId,{type:"job-started",job:result})}catch{}
    return result;
  }
  if(req.type==="job-action"){
    const tabId=own?req.tabId:sender.tab?.id;
    const saved=await storage(),record=saved[tabKey(tabId)];
    const match=record?.id===req.id&&(own||record.page===pageKey(sender.tab?.url||sender.url));
    if(!req.id||!Number.isInteger(tabId)||(!match&&!(own&&saved.lastNovaJob===req.id))||
       !["pause","resume","open"].includes(req.action))throw Error("Geçersiz işlem.");
    const result=await localRequest("control",{id:req.id,action:req.action});
    if(match)await badgeProgress(tabId,result);
    return result;
  }
  if(req.type==="job-status"){
    if(!own&&!sender.tab)throw Error("Geçersiz kaynak.");
    const r=await localRequest("job",{id:String(req.id||"")});
    const tabId=own?req.tabId:sender.tab.id;
    const record=(await storage())[tabKey(tabId)];
    if(record?.id===r.id)await badgeProgress(tabId,r);
    return r
  }
  if(req.type==="latest-job"){
    if(!own&&!sender.tab)throw Error("Geçersiz kaynak.");
    return await latest(sender.tab?.id??(own?req.tabId:null),sender.tab?.url||(own?req.page:"")||req.page,own);
  }
  if(!own)throw Error("Bu işlem yalnızca uzantı ekranından yapılabilir.");
  if(req.type==="pair"){
    const pair=pairParts(req.code);const status=await localRequest("status",undefined,pair);
    await call(api.storage.local.set,api.storage.local,{pairCode:String(req.code).trim()});return status;
  }
  if(req.type==="status")return {...await localRequest("status"),...await settings()};
  if(req.type==="auto-connect")return {...await ensureConnection(),...await settings()};
  if(req.type==="preferences")return {ok:true,...await settings(),paired:!!(await storage()).pairCode};
  if(req.type==="save-settings"){
    const old=await settings(),next={overlay:typeof req.overlay==="boolean"?req.overlay:old.overlay,blockedHosts:old.blockedHosts};
    if(typeof req.host==="string"&&req.host.length<254){
      next.blockedHosts=old.blockedHosts.filter(h=>h!==req.host);
      if(req.blocked)next.blockedHosts.push(req.host);
    }
    await call(api.storage.local.set,api.storage.local,next);return {ok:true,...next};
  }
  if(req.type==="disconnect"){await call(api.storage.local.remove,api.storage.local,"pairCode");return {ok:true}}
  throw Error("Geçersiz işlem.");
 })().then(respond,e=>respond({ok:false,error:e.message,canOpen:!!e.canOpen}));
 return true;
});
